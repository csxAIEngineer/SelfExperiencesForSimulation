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
    offers = build_offers(outcomes, responses, sample, stimuli)
    by_sub: dict[str, list[dict]] = {}
    for o in offers:
        by_sub.setdefault(str(o["subject_id"]), []).append(o)
    mr, hr = [], []
    for sid, rows in by_sub.items():
        if rows and all(o["human_code"] is not None and o["model_code"] is not None for o in rows):
            mr.append(sum(o["model_code"] for o in rows) / len(rows))
            hr.append(sum(o["human_code"] for o in rows) / len(rows))
    bench = {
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
    args = parser.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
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
    for model in models:
        cfg = dict(config)
        cfg["model"] = model
        if multi:
            out = Path(str(cfg["output"]))
            cfg["output"] = str(out.with_name(f"{out.stem}__{model}{out.suffix}"))
        try:
            report = score_run(ROOT, cfg)
        except (OSError, ValueError, KeyError) as exc:
            print(f"error[{model}]: {exc}", file=sys.stderr)
            rc = 1
            continue
        try:
            bench, curves = benchmark_and_curve(ROOT, cfg, model)
        except (OSError, ValueError, KeyError) as exc:
            print(f"warn[{model}]: benchmark/curve skipped: {exc}", file=sys.stderr)
            bench, curves = None, None
        if bench is not None:
            pp = (report["datasets"].get("twin2k_500") or {}).get("pricing_person") or {}
            bench["r_person"] = (pp.get("cross_person_pearson") or {}).get("value")
            bench["sd_ratio"] = (pp.get("sd_ratio") or {}).get("value")
            report["benchmark"] = bench
            # score_run 已先落盘；补写含 benchmark 的完整报告
            _rel(ROOT, cfg["output"]).write_text(
                json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            curves_by_model[model] = curves["model"]
            human_curve = curves["human"]
            for side in ("model", "human"):
                for r in curves[side]:
                    csv_rows.append({"series": model if side == "model" else "human", **r})
        if multi:
            ds = report["datasets"].get("twin2k_500", {})
            pp = ds.get("pricing_person") or {}
            micro = (pp.get("individual_accuracy_micro") or {}).get("value")
            b = report.get("benchmark") or {}
            print(f"{model}: indiv_acc_micro={micro} |Δμ|={b.get('dmu_abs_aggregate_tvd')} "
                  f"r_person={b.get('r_person')} sd_ratio={b.get('sd_ratio')}")
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2))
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
