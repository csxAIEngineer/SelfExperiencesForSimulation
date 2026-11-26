"""Section 8 report writer. No total score, no ranking."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .phrasing import assert_clean, lint_text


ETHICS = (
    "本评测使用已有调查回答，不采集新的人类被试，不输出可直接识别个人的原始人格全文。"
    "报告中的数字孪生用语降级为 persona-conditioned simulation proxy / "
    "individualized simulation benchmark，不构成对数字孪生的强保真承诺。"
)


@dataclass
class LayerBlock:
    layer: str
    primary_value: Any
    ceiling: Any
    floor: Any
    attainment: Any
    bootstrap_ci: Any
    placebo: Any
    verdict: str
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def write_json(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2, default=_default)
    assert_clean(text)
    path.write_text(text)


def write_markdown(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    assert_clean(text)
    path.write_text(text)


def _default(o):
    if hasattr(o, "to_dict"):
        return o.to_dict()
    if hasattr(o, "__dict__") and not isinstance(o, type):
        try:
            return asdict(o)
        except TypeError:
            return repr(o)
    return repr(o)


def render_markdown(report: dict) -> str:
    lines = []
    lines.append("# 门控式三层真实性评测报告")
    lines.append("")
    lines.append("本文件是判定尺的输出。四层门控各自判定，没有加权和，也没有总分。")
    lines.append("")
    meta = report.get("meta") or {}
    lines.append("## 口径")
    lines.append("")
    lines.append(f"- 主真值波次：{meta.get('truth_wave', '未提供')}")
    lines.append(f"- TVD 口径：{meta.get('tvd_version', '聚合版 |mean(P)-mean(y)|')}")
    lines.append(f"- 样本角色：{meta.get('sample_role', '未提供')}")
    lines.append(f"- 评估 n：{meta.get('eval_n', '未提供')}；估表 n：{meta.get('train_n', '未提供')}")
    lines.append(f"- persona 哈希：{meta.get('persona_hashes', '未提供')}")
    lines.append("")
    anchors = report.get("anchors")
    lines.append("## 锚点（须在看模型结果之前锁定）")
    lines.append("")
    if not anchors:
        lines.append("未提供")
    else:
        g1 = anchors.get("g1") or anchors
        lines.append(f"- 样本：{g1.get('sample', anchors.get('sample', '未提供'))}")
        lines.append(f"- dmu_ceiling = {g1.get('dmu_ceiling')}；dmu_floor = {g1.get('dmu_floor')}")
        lines.append(f"- r_ceiling = {g1.get('r_ceiling')}；r_floor = {g1.get('r_floor', 0)}")
        lines.append(f"- sdr_ceiling = {g1.get('sdr_ceiling')}")
        lines.append(f"- 计算方法：{g1.get('source', anchors.get('source', '未提供'))}")
    lines.append("")
    lines.append("## 逐层判定")
    lines.append("")
    lines.append("| layer | 主判据原始值 | ceiling | floor | 达成率 | bootstrap 95% CI | placebo | 通过 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for block in report.get("layers") or []:
        lines.append(
            "| {layer} | {primary_value} | {ceiling} | {floor} | {attainment} | {bootstrap_ci} | {placebo} | {verdict} |".format(
                **{k: _cell(block.get(k)) for k in (
                    "layer", "primary_value", "ceiling", "floor", "attainment",
                    "bootstrap_ci", "placebo", "verdict",
                )}
            )
        )
    lines.append("")
    if report.get("g0_overall") == "不构成个体级孪生":
        lines.append("G0 未通过：整体判「不构成个体级孪生」。以下 G1–G3 只作诊断，不计入结论。")
        lines.append("")
    card = report.get("g1_card")
    lines.append("## G1 评分卡")
    lines.append("")
    if not card:
        lines.append("未提供")
    else:
        for key in ("dmu", "r", "r_ci", "sdr", "s_pos", "s_r", "s_sd", "s_sd_star", "s_gate", "g1_pass"):
            lines.append(f"- {key}: {card.get(key, '未提供')}")
        lines.append("- S_gate 是 G1 层门控分，不是全套评测的总分。")
    lines.append("")
    lines.append("## 反向单元测试（§7）")
    lines.append("")
    lines.append("| 机制 | 期望 | 实际 | 状态 |")
    lines.append("| --- | --- | --- | --- |")
    for row in report.get("unit_tests") or []:
        lines.append(
            f"| {row.get('mechanism')} | {row.get('expected_verdict')} | {row.get('actual_verdict')} | {row.get('status')} |"
        )
    if not report.get("unit_tests"):
        lines.append("| 未提供 |  |  |  |")
    lines.append("")
    gaps = report.get("protocol_gaps") or []
    lines.append("## 协议缺口")
    lines.append("")
    if not gaps:
        lines.append("本报告未另外发明判据。已登记的操作化见各层 notes。")
    else:
        for g in gaps:
            lines.append(f"- {g}")
    lines.append("")
    lines.append("## 提交元数据")
    lines.append("")
    sub = report.get("submission") or {}
    for key in ("model", "call_date", "temperature", "seeds", "prompt_sha256"):
        lines.append(f"- {key}: {sub.get(key, '未提供')}")
    if sub.get("prompt_text"):
        lines.append("")
        lines.append("### prompt 原文")
        lines.append("")
        lines.append("```")
        lines.append(sub["prompt_text"])
        lines.append("```")
    else:
        lines.append("- prompt 原文：未提供")
    lines.append("")
    lines.append("## token 成本")
    lines.append("")
    lines.append((report.get("token_cost") or "未提供"))
    lines.append("")
    lines.append("## 伦理声明")
    lines.append("")
    lines.append(ETHICS)
    lines.append("")
    text = "\n".join(lines)
    hits = lint_text(text)
    if hits:
        raise ValueError("生成报告时触发 §9 禁用语：" + "；".join(h.phrase for h in hits))
    return text


def _cell(value: Any) -> str:
    if value is None or value == "":
        return "未提供"
    if isinstance(value, float):
        return f"{value:.6g}"
    if isinstance(value, (list, tuple)):
        return ", ".join(_cell(v) for v in value)
    return str(value).replace("|", "\\|")


def assemble_report(
    *,
    meta: dict,
    anchors: dict | None,
    layers: list[dict],
    g1_card: dict | None,
    unit_tests: list[dict] | None,
    submission: dict | None,
    protocol_gaps: list[str] | None,
    g0_overall: str | None = None,
    token_cost: str | None = None,
    extras: dict | None = None,
) -> dict:
    report = {
        "meta": meta,
        "anchors": anchors,
        "layers": layers,
        "g1_card": g1_card,
        "unit_tests": unit_tests or [],
        "submission": submission or {},
        "protocol_gaps": protocol_gaps or [],
        "g0_overall": g0_overall,
        "token_cost": token_cost or "未提供",
        "ethics": ETHICS,
        "extras": extras or {},
    }
    return report
