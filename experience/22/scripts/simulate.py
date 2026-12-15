#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experience 22 simulate: PSI 80 ordinal items, narrative vs demo-only card (qwen4-max).

FAIL-CLOSED gates (both required, else exit 2):
  1. license: config approved=true OR env PSI_APPROVED=1  (PSI academic prior approval)
  2. stimuli: config/stimuli.json present with item text + reverse-keying
     (PSI dataset ships responses only; BFI-2 / Spector-2010 wording must be sourced
      from the public instruments; gold is already reverse-coded upstream, so model
      raw answers are reverse-coded here before scoring).

    python3 scripts/simulate.py --arm narrative [--limit-subjects 30]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "config/simulate.json"))
    ap.add_argument("--arm", choices=["narrative", "demo", "shuffled_global",
                                      "shuffled_stratum"], default="narrative")
    ap.add_argument("--pairmap", choices=["pilot30", "all"], default="pilot30",
                    help="which pair map / subject set the shuffled arm draws cards from")
    ap.add_argument("--provider", default=None, choices=["qwen", "cr"],
                    help="defaults to config provider")
    ap.add_argument("--limit-subjects", type=int, default=None)
    ap.add_argument("--model", default=None, help="override config model")
    ap.add_argument("--retry-split", type=int, default=0, metavar="SIZE",
                    help="for still-failing batches, re-run in sub-batches of SIZE items and merge")
    ap.add_argument("--retry-failed", action="store_true",
                    help="delete batches containing parse errors, then re-run only those")
    ap.add_argument("--temperature", type=float, default=None,
                    help="override config temperature (gpt-5.6-sol uses 1.0 per 01 caliber)")
    ap.add_argument("--reasoning-effort", default=None, choices=["low", "medium", "high"],
                    help="CR only: set reasoning_effort (Atypica hardcodes low; our baseline "
                         "omits it). When set, storage gets an -effort-<level> suffix.")
    ap.add_argument("--blocks", default="BFI2,OCB,CWB",
                    help="comma list; use BFI2 alone to avoid OCB/CWB copyright gate")
    args = ap.parse_args(argv)
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    if not (cfg.get("approved") is True or os.environ.get("PSI_APPROVED") == "1"):
        print("REFUSED: PSI academic prior approval not confirmed "
              "(set config approved=true or PSI_APPROVED=1 after approval)", file=sys.stderr)
        return 2
    blocks = [b.strip() for b in args.blocks.split(",") if b.strip()]
    needs_scales = any(b in ("OCB", "CWB") for b in blocks)
    if needs_scales and not (cfg.get("scales_approved") is True
                             or os.environ.get("SCALES_APPROVED") == "1"):
        print("REFUSED: OCB-C/CWB-C copyright reserved (Fox & Spector); set scales_approved=true "
              "after permission, or run --blocks BFI2", file=sys.stderr)
        return 2
    stimuli_path = ROOT / cfg.get("stimuli", "config/stimuli.json")
    if not stimuli_path.is_file():
        print(f"REFUSED: stimuli not sourced ({stimuli_path}); "
              "BFI-2 / Spector-2010 item wording + reverse keys required", file=sys.stderr)
        return 2
    stimuli = json.loads(stimuli_path.read_text(encoding="utf-8"))
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    model = args.model or cfg.get("model", "qwen4-max")
    provider = args.provider or str(cfg.get("provider") or "qwen")
    if provider == "qwen":
        from qwen_api.client import chat_payload

        def call(messages, model, temperature, timeout):
            from types import SimpleNamespace
            payload = chat_payload(messages, model=model, temperature=temperature, timeout=timeout)
            return SimpleNamespace(content=payload["choices"][0]["message"]["content"], raw=payload)

        known = {"qwen3.6-flash", "qwen4-max"}
        Err = Exception
    else:
        from cr_api import CRClient, CRError
        client = CRClient(env_path=str(ROOT / ".env"))
        from cr_api.client import TEXT_MODELS
        known = {m for fam in TEXT_MODELS.values() for m in fam}
        # 22-local allowlist: shared cr_api is byte-identical across 01-12 and must not
        # be edited; models verified live on the CR endpoint are listed here instead.
        known |= {str(m) for m in (cfg.get("cr_extra_models") or [])}

        def call(messages, model, temperature, timeout):
            return client.chat(messages, model=model, temperature=temperature, timeout=timeout,
                               reasoning_effort=args.reasoning_effort)

        Err = CRError
    if model not in known:
        print(f"REFUSED: {model} not authorized for provider={provider}", file=sys.stderr)
        return 2
    pre = ROOT / "outputs/psi"
    items = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pair_src = {}
    if args.arm.startswith("shuffled_"):
        card_file = pre / f"cards_{args.arm}.{args.pairmap}.jsonl"
        if not card_file.is_file():
            print(f"REFUSED: {card_file.name} missing - run scripts/make_pairmap.py "
                  f"--subjects {args.pairmap} and then scripts/make_shuffled_cards.py "
                  f"--subjects {args.pairmap}", file=sys.stderr)
            return 2
        card_rows = [json.loads(x) for x in card_file.read_text(encoding="utf-8").splitlines()
                     if x.strip()]
        cards = {r["subject_id"]: r["card_text"] for r in card_rows}
        pair_src = {r["subject_id"]: r["card_source_pid"] for r in card_rows}
        storage = f"{model}__{args.arm}-{args.pairmap}"
    else:
        cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
                 for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
        storage = f"{model}__{args.arm}"
    if args.reasoning_effort:
        storage = f"{storage}-effort-{args.reasoning_effort}"
    pids = plan["subject_ids"][: args.limit_subjects] if args.limit_subjects else plan["subject_ids"]
    absent = [p for p in pids if p not in cards]
    if absent:
        print(f"REFUSED: {len(absent)} subjects have no card in arm={args.arm} "
              f"(first: {absent[:3]}); check --pairmap / --limit-subjects", file=sys.stderr)
        return 2
    mdir = ROOT / "output/responses" / storage
    (mdir / "batches").mkdir(parents=True, exist_ok=True)
    system = ("You answer as the person described in the card. Reply with one JSON object and no "
              'other text: {"answers":[{"question_id":"<id>","answer":"<1-5>"}]}. '
              "1=disagree strongly / never, 5=agree strongly / always. Copy ids exactly.")
    import threading
    lock = threading.Lock()
    done = [0]

    def run_batch(pid, bid, cols):
        bp = mdir / "batches" / f"{pid}__{bid}.json"
        if bp.is_file():
            return json.loads(bp.read_text(encoding="utf-8"))
        user = cards[pid] + "\n\nItems:\n" + "\n".join(
            f"{c}: {stimuli[c]['text']}" for c in cols if c in stimuli)
        attempts = int(cfg.get("attempts", 6))
        res = None
        last_err = None
        for k in range(attempts):
            try:
                res = call([{"role": "system", "content": system},
                            {"role": "user", "content": user}],
                           model=model, temperature=args.temperature if args.temperature is not None else float(cfg.get("temperature", 0.0)),
                           timeout=float(cfg.get("timeout", 900)))
                if not str(getattr(res, "content", "") or "").strip():
                    raise RuntimeError("empty completion")
                break
            except (Err, OSError, TimeoutError, ValueError, RuntimeError) as exc:  # transport/API/empty
                last_err = exc
                time.sleep(min(30, 2 ** k))
        if res is None:
            with lock:
                done[0] += 1
            return {"status": "failed", "subject_id": pid, "batch_id": bid, "rows": [],
                    "error": f"{type(last_err).__name__}: {last_err}"}
        raw = str(getattr(res, "content", "") or "")
        rows = []
        try:
            ans = {a["question_id"]: str(a["answer"]).strip()
                   for a in json.loads(raw[raw.index("{"):raw.rindex("}") + 1])["answers"]}
        except (ValueError, KeyError):
            ans = {}
        for c in cols:
            v = ans.get(c)
            rev = bool(stimuli.get(c, {}).get("reverse"))
            scored = str(6 - int(v)) if (rev and v in {"1", "2", "3", "4", "5"}) else v
            rows.append({"subject_id": pid, "item_id": c, "raw_answer": v,
                         "csv_values": {c: scored} if scored in {"1", "2", "3", "4", "5"} else {},
                         "parse_error": None if scored in {"1", "2", "3", "4", "5"} else "unmapped"})
        res = {"status": "ok" if all(r["parse_error"] is None for r in rows) else "parse_error",
               "subject_id": pid, "batch_id": bid, "rows": rows}
        bp.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        with lock:
            done[0] += 1
            (mdir / "progress.json").write_text(json.dumps(
                {"completed_batches": done[0], "arm": args.arm}, ensure_ascii=False), encoding="utf-8")
        return res

    block_of = {c: ("BFI2" if c.startswith("Item") else c.rstrip("0123456789"))
                for c in items}
    tasks = [(pid, f"b{i:02d}", [c for c in cols if block_of[c] in blocks])
             for pid in pids for i, cols in enumerate(plan["batches"][pid])]
    tasks = [t for t in tasks if t[2]]
    if args.retry_failed:
        import shutil
        n_dropped = 0
        for bp in sorted(mdir.glob("batches/*.json")):
            try:
                payload = json.loads(bp.read_text(encoding="utf-8"))
            except ValueError:
                payload = {}
            if payload.get("status") != "ok":
                bp.unlink()
                n_dropped += 1
        print(f"retry-failed: dropped {n_dropped} non-ok batches (others stay cached)", flush=True)
        done[0] = 0
    (mdir / "errors.jsonl").unlink(missing_ok=True)
    with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 4))) as ex:
        results = list(ex.map(lambda t: run_batch(*t), tasks))
    rows = [r for res in results for r in res["rows"]]
    with (mdir / "responses.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if args.retry_split:
        n_split = 0
        for pid, bid, item_cols in tasks:
            bp = mdir / "batches" / f"{pid}__{bid}.json"
            if bp.is_file():
                try:
                    if json.loads(bp.read_text(encoding="utf-8")).get("status") == "ok":
                        continue
                except ValueError:
                    pass
            merged = {}
            for k in range(0, len(item_cols), args.retry_split):
                sub = item_cols[k:k + args.retry_split]
                sub_res = run_batch(pid, f"{bid}s{k // args.retry_split}", sub)
                merged.update({r["item_id"]: r for r in sub_res["rows"]})
            rows = [merged[c] for c in item_cols if c in merged]
            res2 = {"status": "ok" if all(r.get("parse_error") is None for r in rows) else "parse_error",
                    "subject_id": pid, "batch_id": bid, "rows": rows,
                    "note": f"recovered via sub-batches of {args.retry_split}"}
            bp.write_text(json.dumps(res2, ensure_ascii=False), encoding="utf-8")
            n_split += 1
        if n_split:
            print(f"retry-split: re-ran {n_split} failing batches in sub-batches", flush=True)
        results = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(mdir.glob("batches/*.json"))
                   if f.name.count("__") == 1 and "s" not in f.name.split("__")[1][:3]]
    for res in results:
        if res.get("status") == "failed":
            with (mdir / "errors.jsonl").open("a", encoding="utf-8") as ef:
                ef.write(json.dumps(res, ensure_ascii=False) + "\n")
    n_failed = sum(1 for res in results if res.get("status") == "failed")
    manifest = {"model": model, "arm": args.arm, "provider": provider,
                "pairmap": (args.pairmap if pair_src else None),
                "pairmap_crc": ("%08x" % (zlib.crc32(json.dumps(
                    {k: pair_src[k] for k in sorted(pair_src)}, sort_keys=True).encode())
                    & 0xFFFFFFFF)) if pair_src else None,
                "n_distinct_card_texts": len({cards[p] for p in pids}),
                "temperature": args.temperature if args.temperature is not None
                else float(cfg.get("temperature", 0.0)),
                "n_subjects": len(pids),
                "n_rows": len(rows),
                "n_error_rows": sum(1 for r in rows if r["parse_error"]),
                "n_failed_batches": n_failed,
                "completed_batches": len(results)}
    (mdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
