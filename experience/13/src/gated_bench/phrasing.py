"""Section 9 phrasing lint. Any hit is a rewrite, not a soft warning."""

from __future__ import annotations

from dataclasses import dataclass

from .constants import FORBIDDEN_PHRASES, FORBIDDEN_SUBSTRINGS

REPLACEMENTS = {
    "六指标综合评价": "六列化简为三个正交量，位置量只作诊断",
    "本 benchmark 总分": "G1 层门控分 S_gate；四层门控无总分",
    "阈值 50 是数据驱动最优": "阈值 50 为预注册默认值（人类重测达成率的一半）",
    "93 人样本外验证": "93 人为估表样本，仅作样本内对照",
    "G0 Top-1 高于随机即通过": "主判据是增量 score_R(B1) − score_R(D0) 的 CI",
    "个体价格弹性已验证": "个体 beta_i 不可识别，仅群体层 (alpha, beta) 可估",
    "剥掉人口学才叫孪生": "B0 basic 必须保留；防查表靠评分侧双向残差化",
    "群体模拟已经能做好": "聚合指标只要求复现边际量，可被零个体信息机制饱和",
    "选对人以后模型就真实了": "G0 只是前置门控，不蕴含 G1–G3 成立",
}


@dataclass
class PhrasingHit:
    phrase: str
    replacement: str | None
    excerpt: str


def lint_text(text: str) -> list[PhrasingHit]:
    hits: list[PhrasingHit] = []
    seen: set[str] = set()
    for phrase in FORBIDDEN_PHRASES + FORBIDDEN_SUBSTRINGS:
        if phrase in seen:
            continue
        seen.add(phrase)
        if phrase and phrase in text:
            hits.append(
                PhrasingHit(
                    phrase=phrase,
                    replacement=REPLACEMENTS.get(phrase),
                    excerpt=_excerpt(text, phrase),
                )
            )
    # Extra patterns that must not appear even as fragments.
    extra = (
        "本 benchmark 总分",
        "benchmark 总分",
        "综合得分",
        "leaderboard",
        "排行榜",
    )
    for phrase in extra:
        if phrase in seen:
            continue
        if phrase in text:
            hits.append(
                PhrasingHit(
                    phrase=phrase,
                    replacement="四层门控无总分、无排名",
                    excerpt=_excerpt(text, phrase),
                )
            )
    return hits


def assert_clean(text: str) -> None:
    hits = lint_text(text)
    if hits:
        listed = "；".join(h.phrase for h in hits)
        raise ValueError(f"报告含 §9 禁用语，须退回重写：{listed}")


def _excerpt(text: str, phrase: str, width: int = 40) -> str:
    i = text.find(phrase)
    if i < 0:
        return ""
    lo = max(0, i - width)
    hi = min(len(text), i + len(phrase) + width)
    return text[lo:hi].replace("\n", " ")
