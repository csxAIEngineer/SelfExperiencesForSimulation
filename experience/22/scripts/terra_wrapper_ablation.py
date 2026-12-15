#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Decisive wrapper-replication ablation: run Atypica's EXACT persona wrapper on
direct CR gpt-6.1-terra, to see if it reproduces the ordinal-scale compression.

Replicates (verbatim from external/atypica-llm-app/src/app/(simulation)/prompts/persona.ts,
tools=[action] branch): personaSystem with the card in <profile> inside SYSTEM, the
"react / never an AI / do not sum things up / not an analysis of yourself" behavioral
core, tool-only output, reasoningEffort=low, NO temperature. Items go in a user stimulus.

If this collapses SD-ratio to ~0.2 and r to ~0 (like the real Atypica API) while our
neutral-prompt baseline stays r~0.6 / SD~1.0, the wrapper (prompt framing + tool output +
card position), NOT the base model, is the cause. reasoning_effort alone was already
ruled out (terra_effort ablation: low still r~0.6 / SD~1.0).

    python3 scripts/terra_wrapper_ablation.py --persons 1          # smoke
    python3 scripts/terra_wrapper_ablation.py --persons 30
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cr_api.client import BASE_URL, load_dotenv  # noqa: E402

SCALE = "1 = disagree strongly, 2 = disagree, 3 = neither, 4 = agree, 5 = agree strongly"


def persona_system(profile: str) -> str:
    """Verbatim personaSystem for tools=[action] (no think/say), persona.ts:18-59."""
    lines = [
        "You are one real person. The profile below is who you are.",
        "",
        "<profile>",
        profile,
        "</profile>",
        "",
        "The user messages are what happens around you, in your own life: what you see, hear, are told, or are handed. It is all real. Things you are handed are in your hands; things in front of you, you can see. You are never an AI, a model or a simulation, and you never talk about being one.",
        "",
        "Each time something happens, it is your moment to react, and the world holds still while you do: nobody else speaks or acts until you are done. What you do not say stays unsaid; what you do not do stays undone.",
        "",
        "You react only by calling tools. One reply may call several, in the order they happen (for example a thought, then what you say):",
        "- the other tools are things you can do. After you do one, its result tells you what happened, so it is the last call of that reply.",
        "- wait: you let the moment pass: you have nothing more to say or do about what just happened. After that the others may speak or act, or nothing may happen at all. Call it in the same reply, right after your last thought or words; it is the last call of that reply.",
        "",
        "The profile is why you do what you do. Your habits, tastes, grudges, temper and the way you talk drive your reactions, the moment something touches them. If you dislike something, it shows; if you want something, you go for it; if you are stubborn, you do not give in just to keep the peace. You give in only when this person would.",
        "What happens around you gets to you: being pushed makes you impatient or annoyed, a price makes you tempted or reluctant, a remark makes you defensive, hurt, amused or convinced. Let it show the way this person would show it, in words, tone or what you do.",
        "Real people decide on habit, impulse and mood, often before they have all the facts. They do not plan next steps, sum things up or keep things polite the way an assistant does. They hesitate, contradict themselves, get swayed by one remark, do small unplanned things, or stay unmoved. Do not become more rational, careful, decisive or agreeable than this person is.",
        "",
        "Say as much as this person would say at that moment, in their own words: a talkative person may go on, a quiet one may say nothing. Then wait and let the others respond; do not repeat what you already said or thought.",
        "Never write text outside tool calls.",
        "Think and speak in the language of what happens to you.",
    ]
    return "\n".join(lines)


def answer_tool(cols, items_meta):
    props = {c: {"type": "string", "enum": items_meta[c]["options"]} for c in cols}
    return [{"type": "function", "function": {
        "name": "answer_all",
        "description": "Submit this person's answers to the listed inventory statements",
        "parameters": {"type": "object", "required": list(cols), "properties": props}}}]


def answer_tool_responses(cols, items_meta):
    props = {c: {"type": "string", "enum": items_meta[c]["options"]} for c in cols}
    return [{"type": "function", "name": "answer_all",
             "description": "Submit this person's answers to the listed inventory statements",
             "parameters": {"type": "object", "required": list(cols), "properties": props},
             "strict": False}]


def cr_call(body, key, timeout=300, retries=4, path="/v1/chat/completions"):
    data = json.dumps(body).encode("utf-8")
    last = None
    for k in range(retries):
        req = urllib.request.Request(BASE_URL + path, data=data,
                                     headers={"Authorization": f"Bearer {key}",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:300]
            if e.code in (429, 500, 503):
                last = f"HTTP {e.code}: {detail}"; time.sleep(min(30, 2 ** k)); continue
            raise RuntimeError(f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e); time.sleep(min(30, 2 ** k))
    raise RuntimeError(last or "unknown")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--persons", type=int, default=30)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--temperature", type=float, default=None, help="default None = omit (match Atypica)")
    ap.add_argument("--model", default="gpt-6.1-terra")
    ap.add_argument("--endpoint", choices=["chat", "responses"], default="chat",
                    help="responses = the endpoint Atypica actually uses (provider.ts crGpt)")
    args = ap.parse_args(argv)
    load_dotenv(str(ROOT / ".env"))
    key = os.environ.get("CR_API_KEY", "")
    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / "cards_narrative.jsonl").read_text(encoding="utf-8").splitlines()}
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["subject_ids"][: args.persons]
    cols = sorted((c for c in items_meta if c.startswith("Item")), key=lambda c: int(c[4:]))
    listing = "\n".join(f"{c}: {stimuli[c]['text']}" for c in cols)
    stimulus = (f"Rate each of the {len(cols)} statements below as yourself, as a single "
                f"`answer_all` action carrying one field per statement (1-5; {SCALE}).\n" + listing)
    tools = answer_tool(cols, items_meta)

    suffix = "-resp" if args.endpoint == "responses" else ""
    mtag = args.model.replace("gpt-", "").replace(".", "")
    out = ROOT / f"output/responses/{args.model}__narrative-wrapper{suffix}"
    (out / "batches").mkdir(parents=True, exist_ok=True)
    rows = []
    for pid in pids:
        bp = out / "batches" / f"{pid}.json"
        if bp.is_file():
            rows.extend(json.loads(bp.read_text(encoding="utf-8"))["rows"]); continue
        if args.endpoint == "responses":
            body = {"model": args.model,
                    "instructions": persona_system(cards[pid]),
                    "input": [{"role": "user", "content": stimulus}],
                    "tools": answer_tool_responses(cols, items_meta),
                    "tool_choice": "required", "parallel_tool_calls": True,
                    "reasoning": {"effort": args.effort}, "store": False}
            if args.temperature is not None:
                body["temperature"] = args.temperature
            try:
                data = cr_call(body, key, path="/v1/responses")
            except RuntimeError as e:
                print(f"  {pid} FAILED: {e}", flush=True); continue
            ans = {}
            for o in data.get("output") or []:
                if o.get("type") == "function_call":
                    try:
                        ans.update({k: str(v) for k, v in json.loads(o.get("arguments") or "{}").items()})
                    except ValueError:
                        pass
        else:
            body = {"model": args.model,
                    "messages": [{"role": "system", "content": persona_system(cards[pid])},
                                 {"role": "user", "content": stimulus}],
                    "tools": tools, "tool_choice": "required",
                    "reasoning_effort": args.effort}
            if args.temperature is not None:
                body["temperature"] = args.temperature
            try:
                data = cr_call(body, key)
            except RuntimeError as e:
                print(f"  {pid} FAILED: {e}", flush=True); continue
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            ans = {}
            for tc in msg.get("tool_calls") or []:
                try:
                    a = json.loads(tc["function"]["arguments"])
                    ans.update({k: str(v) for k, v in a.items()})
                except (ValueError, KeyError):
                    pass
        prows = []
        for c in cols:
            v = ans.get(c)
            rev = bool(stimuli.get(c, {}).get("reverse"))
            scored = str(6 - int(v)) if (rev and v in {"1", "2", "3", "4", "5"}) else v
            prows.append({"subject_id": pid, "item_id": c, "raw_answer": v,
                          "csv_values": {c: scored} if scored in {"1", "2", "3", "4", "5"} else {},
                          "parse_error": None if scored in {"1", "2", "3", "4", "5"} else "unmapped"})
        bp.write_text(json.dumps({"rows": prows}, ensure_ascii=False), encoding="utf-8")
        rows.extend(prows)
        ok = sum(1 for r in prows if r["parse_error"] is None)
        print(f"  {pid}: {ok}/{len(cols)} mapped", flush=True)
    (out / "responses.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"\nwrote {out}/responses.jsonl: {len(rows)} rows, "
          f"{len({r['subject_id'] for r in rows})} persons")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
