#!/usr/bin/env python3
"""Score local CR simulation responses against held-out human outcomes.

    python3 scripts/evaluate.py

Does not call a model. Writes the report to the path in ``config/evaluate.json``.
That path is under ``outputs/`` and is not committed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

def _experiment_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _data_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "data" / "DATA.md").is_file() or (p / "data" / "locks").is_dir():
            return p
    raise SystemExit("cannot find shared data/ directory (expected the repo root that contains data/)")


ROOT = _experiment_root()  # this experiment folder (experience/NN)
DATA_ROOT = _data_root(ROOT)
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from popbench.evaluate.score import score_run  # noqa: E402
from popbench.evaluate.demand import build_offers  # noqa: E402
from popbench.evaluate.stimulus import parse_stimulus  # noqa: E402
from popbench.evaluate.metrics import pearson, sd_ratio  # noqa: E402


DEFAULT_ANCHORS = ROOT.parent / "13" / "output" / "anchors" / "insample93_wave3_anchors.json"


def _clip01(x: float) -> float:
    return max(0.0, min(1.0, x))


def g1_scores(bench: dict, anchors_path: Path, wave: str) -> dict:
    """按 gated_bench.g1 的公式把 |Δμ| / r_person / SD 比 归一为 0–100 分。

    S_pos = 100*clip01((dmu_floor-|Δμ|)/(dmu_floor-dmu_ceiling))
    S_r   = 100*clip01((r-r_floor)/(r_ceiling-r_floor))
    S_sd  = 100*clip01(sdr/sdr_ceiling)；二值臂 S_sd* = S_sd；S_gate = min(S_r, S_sd*)。
    锚点默认用 13 已入库锚点文件中与真值波次匹配的那组（wave4 用 secondary）。
    """
    import math
    payload = json.loads(anchors_path.read_text(encoding="utf-8"))
    g1 = payload["g1"] if wave == "wave3" else payload["secondary_wave_anchors"]["g1"]
    if g1.get("truth_wave") != wave:
        raise ValueError(f"anchors truth_wave {g1.get('truth_wave')} != requested {wave}")
    dmu, r, sdr = bench["dmu_abs_aggregate_tvd"], bench["r_person"], bench["sd_ratio"]
    n = bench["n_complete_subjects"]
    out = {"anchors_wave": wave, "anchors_source": str(anchors_path)}
    if dmu is None or r is None or sdr is None or n < 4:
        out.update({"S_pos": None, "S_r": None, "S_sd": None, "S_sd_star": None, "S_gate": None,
                    "g1_criteria_1_3_pass": None})
        return out
    s_pos = 100 * _clip01((g1["dmu_floor"] - dmu) / (g1["dmu_floor"] - g1["dmu_ceiling"]))
    s_r = 100 * _clip01((r - g1["r_floor"]) / (g1["r_ceiling"] - g1["r_floor"]))
    s_sd = 100 * _clip01(sdr / g1["sdr_ceiling"]) if g1["sdr_ceiling"] else float("nan")
    z = math.atanh(max(-0.999999, min(0.999999, r)))
    se = 1.0 / math.sqrt(n - 3)
    ci_lo, ci_hi = math.tanh(z - 1.959963985 * se), math.tanh(z + 1.959963985 * se)
    s_sd_star = s_sd  # 二值抽样臂无去抽样视图
    s_gate = min(s_r, s_sd_star)
    c1 = s_r >= 50 and ci_lo > 0
    c2 = s_sd_star >= 50
    c3 = s_gate >= 50
    eval_n = int(payload.get("eval_n") or 93)
    complete_matrix = n == eval_n
    out.update({"S_pos": s_pos, "S_r": s_r, "S_sd": s_sd, "S_sd_star": s_sd_star, "S_gate": s_gate,
                "r_ci_lo": ci_lo, "r_ci_hi": ci_hi,
                "criterion1_r": c1, "criterion2_sd": c2, "criterion3_gate": c3,
                "g1_criteria_1_3_pass": bool(c1 and c2 and c3),
                "complete_matrix": complete_matrix,
                "g1_official_pass": bool(c1 and c2 and c3 and complete_matrix),
                "criterion4_placebo": "未提供（本入口不做打乱配对检验）"})
    return out


def matched_block(responses: list, outcomes: list) -> dict:
    """选项对齐后的逐题 TVD / Top-1（归档表 matched_mean_* 列的口径）。"""
    from popbench.evaluate.options import binary_codebook, code_purchase
    from popbench.evaluate.metrics import total_variation_distance, distribution_top1_accuracy
    human: dict[tuple[str, str], str] = {}
    opts: dict[str, set] = {}
    for row in outcomes:
        sid = str(row.get("subject_id") or "")
        for item in row.get("items") or []:
            qid = str(item.get("question_id") or "")
            ans = str(item.get("answer") or "").strip()
            human[(sid, qid)] = ans
            if ans:
                opts.setdefault(qid, set()).add(ans)
    books = {q: binary_codebook(sorted(o)) for q, o in opts.items()}
    pairs: dict[str, list[tuple[int, int]]] = {}
    for row in responses:
        key = (str(row.get("subject_id")), str(row.get("question_id")))
        if key not in human or row.get("parse_error"):
            continue
        qid = key[1]
        book = books.get(qid)
        if not book:
            continue
        hc = code_purchase(human[key], book)
        mc = code_purchase(str(row.get("answer") or "").strip(), book)
        if hc is None:
            continue
        # 归档 matched 口径：unmapped 模型回复记为第三类（不丢弃、不强制 0）
        pairs.setdefault(qid, []).append((hc, 2 if mc is None else mc))
    tvds, top1s = [], []
    for qid, ps in sorted(pairs.items()):
        sh = [sum(1 for h, _ in ps if h == v) / len(ps) for v in (0, 1, 2)]
        sm = [sum(1 for _, m in ps if m == v) / len(ps) for v in (0, 1, 2)]
        tvds.append(total_variation_distance(sm, sh))
        top1s.append(distribution_top1_accuracy(sm, sh))
    return {"mean_tvd": (sum(tvds) / len(tvds)) if tvds else None,
            "mean_top1_acc": (sum(top1s) / len(top1s)) if top1s else None,
            "n_items": len(tvds)}


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _rel(root: Path, value: object) -> Path:
    p = Path(str(value))
    return p if p.is_absolute() else root / p


def benchmark_and_curve(root: Path, config: dict, model: str):
    """Benchmark 三指标 + 价格档位×购买率曲线（产品等权，锁定样本）。

    ① |Δμ| = |mean(模型人均购买率) - mean(真人人均购买率)|，完整个案上计算；
       二值情形下等于聚合版 TVD。② r_person = 跨人 Pearson。③ SD 比。
    不修改共享 popbench；与 G1 的 dmu_aggregate / r / sdr 同口径。
    """
    outcomes = _load_jsonl(_rel(root, config["outcomes_dir"]) / "twin2k_500" / "outcomes.jsonl")
    responses = _load_jsonl(_rel(root, config["responses_dir"]) / model / "twin2k_500" / "responses.jsonl")
    sample = json.loads((root / "persona" / "sample.json").read_text(encoding="utf-8"))["subject_ids"]
    sample_set = set(sample)
    stimuli = {}
    for row in outcomes:
        sid = str(row.get("subject_id") or "")
        if sid not in sample_set:
            continue
        for item in row.get("items") or []:
            st = parse_stimulus(str(item.get("question_text") or ""))
            if st is not None:
                stimuli[(sid, str(item.get("question_id")))] = st
    resp_subjects = {str(r.get("subject_id")) for r in responses}
    matches = resp_subjects == set(sample)
    cohort = sample if matches else sorted(resp_subjects)
    if not matches:
        stimuli = {}
        cohort_set = set(cohort)
        for row in outcomes:
            sid = str(row.get("subject_id") or "")
            if sid not in cohort_set:
                continue
            for item in row.get("items") or []:
                st = parse_stimulus(str(item.get("question_text") or ""))
                if st is not None:
                    stimuli[(sid, str(item.get("question_id")))] = st
    offers = build_offers(outcomes, responses, cohort, stimuli)
    by_sub: dict[str, list[dict]] = {}
    for o in offers:
        by_sub.setdefault(str(o["subject_id"]), []).append(o)
    mr, hr = [], []
    for sid, rows in by_sub.items():
        if rows and all(o["human_code"] is not None and o["model_code"] is not None for o in rows):
            mr.append(sum(o["model_code"] for o in rows) / len(rows))
            hr.append(sum(o["human_code"] for o in rows) / len(rows))
    bench = {
        "cohort_matches_sample": matches,
        "n_response_subjects": len(resp_subjects),
        "n_complete_subjects": len(mr),
        "mean_model_rate": (sum(mr) / len(mr)) if mr else None,
        "mean_human_rate": (sum(hr) / len(hr)) if hr else None,
        "dmu_abs_aggregate_tvd": (abs(sum(mr) / len(mr) - sum(hr) / len(hr))) if mr else None,
        "r_person_recomputed": pearson(mr, hr) if len(mr) >= 2 else None,
        "sd_ratio_recomputed": sd_ratio(mr, hr) if len(mr) >= 2 else None,
    }
    # 价格档位以常规价（=最高价/2，已核 40 产品 max/regular 恒为 2）为分母：0–200%，步长 20%
    maxima: dict[str, float] = {}
    for o in offers:
        if o["price_usd"] is not None and o["product"]:
            maxima[o["product"]] = max(maxima.get(o["product"], 0.0), float(o["price_usd"]))
    curves = {"model": _curve_by_regular_pct(offers, "model", maxima),
              "human": _curve_by_regular_pct(offers, "human", maxima)}
    return bench, curves


def _curve_by_regular_pct(offers: list, side: str, maxima: dict) -> list:
    """产品等权购买率 × 价格档位（占常规价百分比，0–200）。"""
    code_key = f"{side}_code"
    grouped: dict[tuple[str, int], list[int]] = {}
    for o in offers:
        code = o[code_key]
        if code is None or not o["product"] or o["price_usd"] is None:
            continue
        ref = maxima.get(o["product"], 0.0) / 2.0
        if ref <= 0:
            continue
        pct = int(round(float(o["price_usd"]) / ref * 100))
        grouped.setdefault((o["product"], pct), []).append(int(code))
    by_pct: dict[int, list[float]] = {}
    counts: dict[int, int] = {}
    for (product, pct), codes in grouped.items():
        by_pct.setdefault(pct, []).append(sum(codes) / len(codes))
        counts[pct] = counts.get(pct, 0) + len(codes)
    return [{"tier": pct, "tier_fraction": pct / 100,
             "purchase_rate": sum(rates) / len(rates),
             "n_products": len(rates), "n_mapped": counts[pct]}
            for pct, rates in sorted(by_pct.items())]


def draw_curve_chart(curves_by_model: dict, human_curve: list, path: Path) -> None:
    """Pillow 折线图：x=价格档位(0–100% of product max)，y=购买率（产品等权）。"""
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/System/Library/Fonts/Hiragino Sans GB.ttc"
    def F(s, b=False):
        return ImageFont.truetype(font_path, s, index=2 if b else 0)
    W, H = 2000, 1150
    im = Image.new("RGBA", (W, H), (250, 249, 247, 255))
    d = ImageDraw.Draw(im)
    ox, oy, pw, ph = 150, 950, 1300, 780
    d.line([(ox, oy - ph), (ox, oy)], fill=(31, 41, 55), width=4)
    d.line([(ox, oy), (ox + pw, oy)], fill=(31, 41, 55), width=4)
    for t in range(0, 201, 20):
        x = ox + pw * t / 200
        d.line([(x, oy), (x, oy + 10)], fill=(31, 41, 55), width=3)
        d.text((x, oy + 22), f"{t}%", font=F(26), fill=(107, 114, 128), anchor="ma")
    for v in range(0, 11, 2):
        y = oy - ph * v / 10
        d.line([(ox - 10, y), (ox, y)], fill=(31, 41, 55), width=3)
        d.line([(ox, y), (ox + pw, y)], fill=(226, 232, 240), width=2)
        d.text((ox - 20, y), f"{v / 10:.1f}", font=F(26), fill=(107, 114, 128), anchor="rm")
    d.text((ox + pw / 2, oy + 70), "价格档位（占常规价的比例，0–200%）", font=F(30, True), fill=(31, 41, 55), anchor="ma")
    d.text((ox - 90, oy - ph - 40), "购买率", font=F(30, True), fill=(31, 41, 55), anchor="ra")
    d.text((ox + pw / 2, 40), "价格档位 × 购买率（产品等权 · 锁定 93 人 · Wave4 金标）", font=F(38, True), fill=(31, 41, 55), anchor="ma")
    palette = [(37, 99, 235), (220, 38, 38), (5, 150, 105), (217, 119, 6),
               (124, 58, 237), (8, 145, 178), (190, 24, 93), (101, 163, 13)]
    series = list(curves_by_model.items()) + [("human（真人）", human_curve)]
    for i, (name, curve) in enumerate(series):
        color = (31, 41, 55) if name.startswith("human") else palette[i % len(palette)]
        width = 9 if name.startswith("human") else 5
        pts = [(ox + pw * r["tier"] / 200, oy - ph * float(r["purchase_rate"])) for r in sorted(curve, key=lambda r: r["tier"])]
        if len(pts) >= 2:
            d.line(pts, fill=color, width=width, joint="curve")
        for p in pts:
            d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill=color)
        ly = 170 + i * 62
        d.line([(1520, ly), (1580, ly)], fill=color, width=width)
        d.text((1600, ly), name, font=F(27, name.startswith("human")), fill=(31, 41, 55), anchor="lm")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path)


def _resolve_models(config: dict, cli_models: list[str] | None) -> list[str]:
    if cli_models:
        return cli_models
    if config.get("model"):
        return [str(config["model"])]
    if config.get("models"):
        return [str(m) for m in config["models"]]
    official = ROOT / "config" / "official_models.json"
    if official.is_file():
        payload = json.loads(official.read_text(encoding="utf-8"))
        return [str(m["id"]) for m in payload.get("official_eight", [])]
    return []


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate local simulation responses.")
    parser.add_argument("config", nargs="?", default=str(ROOT / "config" / "evaluate.json"))
    parser.add_argument("--model", action="append", default=None,
                        help="model id(s) to score; repeatable; overrides config model/models")
    parser.add_argument("--responses-dir", default=None,
                        help="override responses_dir, e.g. output/responses (fetched raw mirror)")
    parser.add_argument("--curve", nargs="?", const=str(ROOT / "output" / "demand_curve_tiers.png"),
                        default=None, metavar="PNG",
                        help="also write tier x purchase-rate line chart + demand_by_tier.csv")
    parser.add_argument("--anchors", default=str(DEFAULT_ANCHORS), help="G1 anchors json (default: 13/output/anchors)")
    parser.add_argument("--anchors-wave", choices=["wave3", "wave4"], default="wave4",
                        help="truth wave of outcomes.jsonl (default wave4)")
    parser.add_argument("--baseline-reports", default=str(ROOT.parent / "01/outputs/evaluate/experience01"),
                        help="01 report dir for score-space delta")
    parser.add_argument("--m0-reports", default=str(ROOT.parent / "10/outputs/evaluate/experience10"),
                        help="10 (M0) report dir for score-space delta")
    parser.add_argument("--t0-reports", default=str(ROOT.parent / "11/outputs/evaluate/experience11"),
                        help="11 (T0) report dir for score-space delta (prob table vs det table)")
    parser.add_argument("--json", action="store_true", help="also dump full report JSON")
    args = parser.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_bench = {}
    for key, dirpath in (("base", args.baseline_reports), ("m0", args.m0_reports), ("t0", args.t0_reports)):
        bdir = Path(dirpath)
        if bdir.is_dir():
            for f in sorted(bdir.glob("report*.json")):
                r = json.loads(f.read_text(encoding="utf-8"))
                base_bench[(key, r["model"])] = r.get("benchmark") or {}
    if args.responses_dir:
        config["responses_dir"] = args.responses_dir
    models = _resolve_models(config, args.model)
    if not models:
        print("error: no model to score; add 'model'/'models' to the config or pass --model <id>",
              file=sys.stderr)
        return 1
    multi = len(models) > 1
    rc = 0
    curves_by_model: dict[str, list] = {}
    human_curve: list = []
    csv_rows: list[dict] = []
    score_rows: list[dict] = []
    for model in models:
        cfg = dict(config)
        cfg["model"] = model
        if multi:
            out = Path(str(cfg["output"]))
            cfg["output"] = str(out.with_name(f"{out.stem}__{model}{out.suffix}"))
        if cfg.get("align_buy"):
            # 干预臂（need-inject / dual-path / T0 / P0）的 answer 字段是字母或思考块，
            # 权威二值在 buy 字段；先映射成官方选项文本再评，落 aligned 副本（outputs/，不入库）
            yes, no = "Yes, I would purchase the product", "No, I would not purchase the product"
            src = _rel(ROOT, cfg["responses_dir"]) / model / "twin2k_500" / "responses.jsonl"
            aligned_root = ROOT / "outputs" / "evaluate" / "aligned"
            dst = aligned_root / model / "twin2k_500" / "responses.jsonl"
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("w", encoding="utf-8") as f:
                for r in _load_jsonl(src):
                    r = dict(r)
                    if r.get("buy") is not None:
                        r["answer"] = yes if int(r["buy"]) == 1 else no
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            cfg["responses_dir"] = str(aligned_root)
        try:
            report = score_run(ROOT, cfg)
        except (OSError, ValueError, KeyError) as exc:
            print(f"error[{model}]: {exc}", file=sys.stderr)
            rc = 1
            continue
        if not cfg.get("skip_benchmark"):
            try:
                report["matched"] = matched_block(
                    _load_jsonl(_rel(ROOT, cfg["responses_dir"]) / model / "twin2k_500" / "responses.jsonl"),
                    _load_jsonl(_rel(ROOT, cfg["outcomes_dir"]) / "twin2k_500" / "outcomes.jsonl"))
            except (OSError, ValueError, KeyError) as exc:
                print(f"warn[{model}]: matched block skipped: {exc}", file=sys.stderr)
        if cfg.get("skip_benchmark"):
            bench, curves = None, None
            report["benchmark"] = {"skipped": "三选一等非二值臂：G1 不适用，不发明二值投影（与 13 口径一致）"}
        else:
            try:
                bench, curves = benchmark_and_curve(ROOT, cfg, model)
            except (OSError, ValueError, KeyError) as exc:
                print(f"warn[{model}]: benchmark/curve skipped: {exc}", file=sys.stderr)
                bench, curves = None, None
        if bench is not None:
            pp = (report["datasets"].get("twin2k_500") or {}).get("pricing_person") or {}
            bench["r_person"] = (pp.get("cross_person_pearson") or {}).get("value")
            bench["sd_ratio"] = (pp.get("sd_ratio") or {}).get("value")
            if bench.get("cohort_matches_sample"):
                try:
                    bench.update(g1_scores(bench, Path(args.anchors), args.anchors_wave))
                except (OSError, ValueError, KeyError) as exc:
                    print(f"warn[{model}]: G1 scores skipped: {exc}", file=sys.stderr)
            else:
                bench["g1_skipped_reason"] = "cohort != insample93（样本外臂不适用 insample93 锚点）"
            report["benchmark"] = bench
            # score_run 已先落盘；补写含 benchmark 的完整报告
            _rel(ROOT, cfg["output"]).write_text(
                json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            if bench.get("cohort_matches_sample"):
                curves_by_model[model] = curves["model"]
                human_curve = curves["human"]
                for side in ("model", "human"):
                    for r in curves[side]:
                        csv_rows.append({"series": model if side == "model" else "human", **r})
        # 12 以 benchmark 四分数为主输出，并给 vs T0(11)/M0(10)/01 的 gate 差；oos 臂 G1 不适用只给原始三值
        b = report.get("benchmark") or {}
        bare = model.split("__dual-path")[0]
        bb = base_bench.get(("base", bare), {})
        bm = base_bench.get(("m0", bare + "__dual-path"), {})
        bt = base_bench.get(("t0", bare + "__dual-path-T0"), {})
        dg = (b.get("S_gate") - bb.get("S_gate")) if (
            b.get("S_gate") is not None and bb.get("S_gate") is not None) else None
        dm = (b.get("S_gate") - bm.get("S_gate")) if (
            b.get("S_gate") is not None and bm.get("S_gate") is not None) else None
        dt = (b.get("S_gate") - bt.get("S_gate")) if (
            b.get("S_gate") is not None and bt.get("S_gate") is not None) else None
        verdict = "n/a" if dg is None else ("提升" if dg > 1 else ("下降" if dg < -1 else "持平"))
        score_rows.append({"model": model, "S_pos": b.get("S_pos"), "S_r": b.get("S_r"),
                           "S_sd": b.get("S_sd"), "S_gate": b.get("S_gate"),
                           "pass_1_3": b.get("g1_criteria_1_3_pass"),
                           "S_gate_T0": bt.get("S_gate"), "delta_vs_T0": dt,
                           "S_gate_M0": bm.get("S_gate"), "delta_vs_M0": dm,
                           "S_gate_01": bb.get("S_gate"), "delta_vs_01": dg, "verdict_vs_01": verdict,
                           "r_person": b.get("r_person"), "sd_ratio": b.get("sd_ratio"),
                           "dmu": b.get("dmu_abs_aggregate_tvd"), "n": b.get("n_response_subjects")})
        fmt = lambda v: f"{v:6.2f}" if isinstance(v, (int, float)) else "   n/a"
        if b.get("S_gate") is not None:
            print(f"{model:44s} S_pos={fmt(b.get('S_pos'))} S_r={fmt(b.get('S_r'))} "
                  f"S_sd={fmt(b.get('S_sd'))} S_gate={fmt(b.get('S_gate'))} "
                  f"pass={b.get('g1_criteria_1_3_pass')} | T0={fmt(bt.get('S_gate'))} ΔT0={fmt(dt)} "
                  f"| M0={fmt(bm.get('S_gate'))} ΔM0={fmt(dm)} | 01={fmt(bb.get('S_gate'))} Δ01={fmt(dg)} {verdict}")
        else:
            print(f"{model:44s} G1 skipped (cohort!=93) | r={fmt(b.get('r_person'))} "
                  f"sd={fmt(b.get('sd_ratio'))} |dmu|={fmt(b.get('dmu_abs_aggregate_tvd'))} n={b.get('n_response_subjects')}")
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
    if score_rows:
        import csv as _csv
        sp = ROOT / "outputs/evaluate/experience12/benchmark_scores.csv"
        sp.parent.mkdir(parents=True, exist_ok=True)
        with sp.open("w", newline="", encoding="utf-8") as f:
            w = _csv.DictWriter(f, fieldnames=list(score_rows[0]))
            w.writeheader()
            w.writerows(score_rows)
        up = sum(1 for r in score_rows if r["verdict_vs_01"] == "提升")
        dn = sum(1 for r in score_rows if r["verdict_vs_01"] == "下降")
        print(f"benchmark scores: {sp} | vs 01: 提升 {up} / 下降 {dn} / 持平或n/a {len(score_rows) - up - dn}")
    if args.curve and curves_by_model:
        import csv as _csv
        csv_path = ROOT / "output" / "demand_by_tier.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = _csv.DictWriter(f, fieldnames=["series", "tier", "tier_fraction", "purchase_rate", "n_products", "n_mapped"])
            w.writeheader()
            w.writerows(csv_rows)
        draw_curve_chart(curves_by_model, human_curve, Path(args.curve))
        print(f"curve: {args.curve} + {csv_path}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
