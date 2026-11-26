import json
from pathlib import Path

import pytest

from demo_sim.constants import EXPECTED_SAMPLE_SHA256, PRICING_BLOCK
from demo_sim.leak import dry_run_plan, prompt_issues
from demo_sim.plan import build_plan, pack_batches
from demo_sim.prompt import build_messages

EXP = Path(__file__).resolve().parents[2]


def _data_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "data" / "DATA.md").is_file() or (p / "data" / "locks").is_dir():
            return p
    raise SystemExit("cannot find shared data/")


def _resolved_config() -> dict:
    path = EXP / "simulation" / "config.example.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    # Paths in the example config are relative to this experiment folder.
    def resolve(value: str) -> str:
        p = Path(value)
        if p.is_absolute():
            return str(p)
        return str((EXP / p).resolve())
    for key, val in list(config.get("paths", {}).items()):
        if isinstance(val, str):
            config["paths"][key] = resolve(val)
    for key in ("output_dir", "report_dir"):
        if key in config and isinstance(config[key], str):
            config[key] = resolve(config[key])
    return config


@pytest.fixture(scope="module")
def plan():
    config = _resolved_config()
    required = [Path(config["paths"][k]) for k in ("question_catalog", "sample", "cards", "outcomes", "wave1_3_response_label", "wave4_response_label")]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        pytest.skip("shared Twin2K files not present: " + ", ".join(missing[:3]))
    return build_plan(config)


def test_locked_sample_and_item_counts(plan):
    assert plan["hashes"]["sample_sha256"] == EXPECTED_SAMPLE_SHA256
    assert plan["n_people"] == 93
    assert plan["n_items_values"] == [651, 655]


def test_no_demographics_and_only_assigned_conditions(plan):
    person = plan["people"][0]
    blocks = {item["block"] for batch in person["batches"] for item in batch["items"]}
    assert "Demographics" not in blocks
    # Between-subject: Linda conditions are mutually exclusive.
    linda = {block for block in blocks if "Linda" in block}
    assert len(linda) == 1
    pricing = [item for batch in person["batches"] for item in batch["items"] if item["block"] == PRICING_BLOCK]
    assert len(pricing) == 40
    catalog = json.loads(Path(_resolved_config()["paths"]["question_catalog"]).read_text())
    catalog_text = {e["QuestionID"]: e["QuestionText"] for e in catalog if e.get("BlockName") == PRICING_BLOCK}
    differ = sum(1 for item in pricing if item["question_text"] != catalog_text.get(item["item_id"]))
    assert differ >= 39


def test_bdi_is_one_item_with_instruction_and_options(plan):
    person = plan["people"][0]
    bdi = [item for batch in person["batches"] for item in batch["items"] if item["item_id"] == "QID126"]
    assert len(bdi) == 1
    assert bdi[0]["kind"] == "mc_multi"
    assert len(bdi[0]["csv_columns"]) == 4
    assert "choose the one statement" in bdi[0]["preamble"].lower()
    assert bdi[0]["options"]


def test_prompts_do_not_leak_human_answers(plan):
    person = plan["people"][0]
    for batch in person["batches"]:
        issues = prompt_issues(person["card_text"], batch["items"])
        assert issues == []
        messages = build_messages(person["card_text"], batch["items"])
        joined = "\n".join(m["content"] for m in messages)
        assert person["card_text"].strip() in joined
        assert "human_answers" not in joined


def test_dry_run_passes(plan):
    result = dry_run_plan(plan)
    assert result["ok"] is True
    assert result["n_prompts"] == sum(person["n_batches"] for person in plan["people"])


def test_pack_batches_does_not_split_an_instrument():
    items = [
        {"instrument_key": "A::1", "block": "A", "item_id": "a1"},
        {"instrument_key": "A::1", "block": "A", "item_id": "a2"},
        {"instrument_key": "A::1", "block": "A", "item_id": "a3"},
    ]
    with pytest.raises(Exception):
        pack_batches(items, max_items=2)
