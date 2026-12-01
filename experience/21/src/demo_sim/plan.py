"""Build per-person batched item plans from the locked sample and catalog."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .assignment import assign_all, load_csv_by_pid
from .catalog import is_descriptive, load_catalog, wave_source
from .constants import (
    BLOCK_TO_FAMILY,
    CARD_VERSION,
    DEFAULT_MAX_ITEMS_PER_BATCH,
    DEMOGRAPHICS_BLOCK,
    EXPECTED_CARDS_SHA256,
    EXPECTED_OUTCOMES_SHA256,
    EXPECTED_PID_SHA256,
    EXPECTED_SAMPLE_SHA256,
    PRICING_BLOCK,
    SAMPLE_SEED,
    SAMPLE_SIZE,
    SURVEY_BLOCK_ORDER,
)
from .hashes import canonical_json, pid_hash, sha256_file, sha256_json, sha256_text
from .stimuli import collect_preambles, build_items_for_entry


class PlanError(ValueError):
    """The administration plan cannot be built without changing the source data."""


def load_sample(path: Path) -> dict[str, Any]:
    sample = json.loads(path.read_text(encoding="utf-8"))
    if int(sample.get("sample_size") or 0) != SAMPLE_SIZE or int(sample.get("seed") or -1) != SAMPLE_SEED:
        raise PlanError(f"{path} is not the locked n={SAMPLE_SIZE} seed={SAMPLE_SEED} sample")
    ids = [str(x) for x in sample.get("subject_ids") or []]
    if len(ids) != SAMPLE_SIZE or len(set(ids)) != SAMPLE_SIZE:
        raise PlanError(f"{path} does not contain {SAMPLE_SIZE} unique subject ids")
    digest = sha256_file(path)
    if digest != EXPECTED_SAMPLE_SHA256:
        raise PlanError(f"sample.json sha256 {digest} does not match the locked sample")
    if pid_hash(ids) != EXPECTED_PID_SHA256:
        raise PlanError("pid hash does not match the locked sample")
    return sample


def load_cards(path: Path, subject_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
    digest = sha256_file(path)
    if digest != EXPECTED_CARDS_SHA256:
        raise PlanError(f"cards.jsonl sha256 {digest} does not match the locked cards")
    found: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            found[str(row["subject_id"])] = row
    missing = [sid for sid in subject_ids if sid not in found]
    if missing:
        raise PlanError(f"cards missing subject ids: {missing[:5]}")
    for sid in subject_ids:
        card = found[sid]
        if card.get("card_version") != CARD_VERSION:
            raise PlanError(f"subject {sid} card_version is {card.get('card_version')}")
        fields = card.get("basic_info")
        if not isinstance(fields, list) or len(fields) != 14:
            raise PlanError(f"subject {sid} card does not have 14 demographic fields")
        text = str(card.get("text") or "")
        if not text.strip():
            raise PlanError(f"subject {sid} card text is empty")
    return found


def load_pricing_texts(path: Path, subject_ids: Sequence[str]) -> dict[str, dict[str, str]]:
    digest = sha256_file(path)
    if digest != EXPECTED_OUTCOMES_SHA256:
        raise PlanError(f"outcomes.jsonl sha256 {digest} does not match the locked outcomes")
    found: dict[str, dict[str, str]] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            sid = str(row["subject_id"])
            if sid not in set(subject_ids):
                continue
            texts: dict[str, str] = {}
            for item in row.get("items") or []:
                qid = str(item["question_id"])
                text = str(item.get("question_text") or "").strip()
                if not text:
                    raise PlanError(f"{sid} {qid} has empty pricing question_text")
                texts[qid] = text
            if len(texts) != 40:
                raise PlanError(f"{sid} does not have 40 pricing texts")
            found[sid] = texts
    missing = [sid for sid in subject_ids if sid not in found]
    if missing:
        raise PlanError(f"outcomes missing subject ids: {missing[:5]}")
    return found


def pack_batches(items: Sequence[Mapping[str, Any]], max_items: int) -> list[list[dict[str, Any]]]:
    if max_items < 1:
        raise PlanError("max_items must be at least 1")
    batches: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    current_block: str | None = None
    index = 0
    while index < len(items):
        instrument = str(items[index]["instrument_key"])
        group = [dict(items[index])]
        index += 1
        while index < len(items) and str(items[index]["instrument_key"]) == instrument:
            group.append(dict(items[index]))
            index += 1
        if len(group) > max_items:
            raise PlanError(
                f"instrument {instrument} has {len(group)} items, above max_items={max_items}; "
                "do not split a single instrument"
            )
        # Keep instrument order. Do not flush merely because BlockName changes;
        # small consecutive experiment blocks are packed up to max_items.
        need_flush = bool(current) and (len(current) + len(group) > max_items)
        if need_flush:
            batches.append(current)
            current = []
        current.extend(group)
        current_block = str(group[0]["block"])
    if current:
        batches.append(current)
    return batches


def build_person_items(
    catalog: Sequence[Mapping[str, Any]],
    *,
    assigned_blocks: Sequence[str],
    pricing_texts: Mapping[str, str],
) -> list[dict[str, Any]]:
    allowed = set(assigned_blocks)
    preambles = collect_preambles(catalog)
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, entry in enumerate(catalog):
        if is_descriptive(entry) or str(entry["BlockName"]) == DEMOGRAPHICS_BLOCK:
            continue
        block = str(entry["BlockName"])
        if block not in allowed:
            continue
        built = build_items_for_entry(
            entry,
            catalog_index=index,
            preamble=preambles.get(index, ""),
            pricing_texts=pricing_texts if block == PRICING_BLOCK else None,
        )
        for item in built:
            if item["item_id"] in seen:
                raise PlanError(f"duplicate item_id {item['item_id']}")
            seen.add(item["item_id"])
            items.append(item)
    order_index = {name: i for i, name in enumerate(SURVEY_BLOCK_ORDER)}

    def sort_key(item: dict) -> tuple[int, int]:
        block = str(item["block"])
        key = BLOCK_TO_FAMILY.get(block, block)
        return (order_index.get(key, 1000), int(item["catalog_index"]))

    items.sort(key=sort_key)
    return items


def attach_human_answers(
    items: Sequence[Mapping[str, Any]],
    *,
    wave13_row: Mapping[str, str],
    wave4_row: Mapping[str, str],
) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for item in items:
        source = wave13_row if item["wave_source"] == "wave1_3" else wave4_row
        human: dict[str, str | None] = {}
        for column in item["csv_columns"]:
            raw = source.get(column, "")
            human[column] = str(raw).strip() if str(raw).strip() != "" else None
        row = dict(item)
        row["human_answers"] = human
        enriched.append(row)
    return enriched


def build_plan(config: Mapping[str, Any]) -> dict[str, Any]:
    paths = config["paths"]
    catalog = load_catalog(Path(paths["question_catalog"]))
    sample = load_sample(Path(paths["sample"]))
    subject_ids = [str(x) for x in sample["subject_ids"]]
    cards = load_cards(Path(paths["cards"]), subject_ids)
    pricing = load_pricing_texts(Path(paths["outcomes"]), subject_ids)
    wanted = set(subject_ids)
    wave13 = load_csv_by_pid(Path(paths["wave1_3_response_label"]), wanted)
    wave4 = load_csv_by_pid(Path(paths["wave4_response_label"]), wanted)
    assignments = assign_all(subject_ids, catalog, wave4)
    max_items = int(config.get("max_items_per_batch") or DEFAULT_MAX_ITEMS_PER_BATCH)

    people: list[dict[str, Any]] = []
    item_counts: list[int] = []
    for sid in subject_ids:
        items = build_person_items(catalog, assigned_blocks=assignments[sid], pricing_texts=pricing[sid])
        items = attach_human_answers(items, wave13_row=wave13[sid], wave4_row=wave4[sid])
        batches = pack_batches(items, max_items)
        item_counts.append(len(items))
        people.append(
            {
                "subject_id": sid,
                "n_items": len(items),
                "n_batches": len(batches),
                "assigned_blocks": assignments[sid],
                "batches": [
                    {
                        "batch_id": f"b{index:02d}",
                        "block": batch[0]["block"],
                        "blocks": sorted({item["block"] for item in batch}),
                        "item_ids": [item["item_id"] for item in batch],
                        "items": batch,
                    }
                    for index, batch in enumerate(batches, start=1)
                ],
                "card_text": cards[sid]["text"],
            }
        )

    dictionary = []
    # Use the first person's items as the unit dictionary plus pricing is person-specific.
    # Store person-independent fields from catalog expansion of a representative 655/651 plan.
    seen_ids: set[str] = set()
    for person in people:
        for batch in person["batches"]:
            for item in batch["items"]:
                if item["item_id"] in seen_ids:
                    continue
                seen_ids.add(item["item_id"])
                dictionary.append(
                    {
                        "item_id": item["item_id"],
                        "parent_qid": item["parent_qid"],
                        "block": item["block"],
                        "kind": item["kind"],
                        "wave_source": item["wave_source"],
                        "csv_columns": item["csv_columns"],
                        "question_type": item["question_type"],
                        "selector": item["selector"],
                    }
                )

    plan = {
        "dataset": "twin2k_500",
        "sample_size": SAMPLE_SIZE,
        "seed": SAMPLE_SEED,
        "subject_ids": subject_ids,
        "max_items_per_batch": max_items,
        "n_people": len(people),
        "n_items_min": min(item_counts),
        "n_items_max": max(item_counts),
        "n_items_values": sorted(set(item_counts)),
        "n_batches_min": min(person["n_batches"] for person in people),
        "n_batches_max": max(person["n_batches"] for person in people),
        "people": people,
        "item_dictionary": dictionary,
        "hashes": {
            "sample_sha256": sha256_file(Path(paths["sample"])),
            "cards_sha256": sha256_file(Path(paths["cards"])),
            "outcomes_sha256": sha256_file(Path(paths["outcomes"])),
            "catalog_sha256": sha256_file(Path(paths["question_catalog"])),
            "wave1_3_label_sha256": sha256_file(Path(paths["wave1_3_response_label"])),
            "wave4_label_sha256": sha256_file(Path(paths["wave4_response_label"])),
            "pid_sha256": pid_hash(subject_ids),
            "config_sha256": sha256_json({k: v for k, v in config.items() if k != "env_path"}),
        },
    }
    plan["hashes"]["plan_sha256"] = sha256_json(_plan_fingerprint(plan))
    return plan


def _plan_fingerprint(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Fingerprint without bulky per-item wording duplication issues: include item ids and pricing texts."""
    people = []
    for person in plan["people"]:
        batches = []
        for batch in person["batches"]:
            items = []
            for item in batch["items"]:
                items.append(
                    {
                        "item_id": item["item_id"],
                        "kind": item["kind"],
                        "wave_source": item["wave_source"],
                        "question_text": item["question_text"],
                        "csv_columns": item["csv_columns"],
                    }
                )
            batches.append({"batch_id": batch["batch_id"], "items": items})
        people.append({"subject_id": person["subject_id"], "batches": batches})
    return {
        "subject_ids": plan["subject_ids"],
        "max_items_per_batch": plan["max_items_per_batch"],
        "hashes": {k: v for k, v in plan["hashes"].items() if k != "plan_sha256"},
        "people": people,
    }


def write_plan(plan: Mapping[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    compact_people = []
    for person in plan["people"]:
        compact_people.append(
            {
                "subject_id": person["subject_id"],
                "n_items": person["n_items"],
                "n_batches": person["n_batches"],
                "assigned_blocks": person["assigned_blocks"],
                "batch_ids": [batch["batch_id"] for batch in person["batches"]],
                "batch_sizes": [len(batch["items"]) for batch in person["batches"]],
                "batch_blocks": [batch["blocks"] for batch in person["batches"]],
            }
        )
    summary = {k: v for k, v in plan.items() if k != "people"}
    summary["people_summary"] = compact_people
    summary_path = output_dir / "plan_summary.json"
    dictionary_path = output_dir / "item_dictionary.json"
    people_path = output_dir / "subject_plans.jsonl"
    hashes_path = output_dir / "hashes.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    dictionary_path.write_text(
        json.dumps(plan["item_dictionary"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with people_path.open("w", encoding="utf-8") as handle:
        for person in plan["people"]:
            handle.write(json.dumps(person, ensure_ascii=False, sort_keys=True) + "\n")
    hashes_path.write_text(json.dumps(plan["hashes"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "plan_summary": str(summary_path),
        "item_dictionary": str(dictionary_path),
        "subject_plans": str(people_path),
        "hashes": str(hashes_path),
    }
