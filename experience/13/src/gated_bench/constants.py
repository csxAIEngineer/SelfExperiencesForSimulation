"""Frozen protocol constants. Do not retune to make results look better."""

from __future__ import annotations

B0_QIDS: tuple[str, ...] = tuple(f"QID{i}" for i in range(11, 25))
N_B0_ITEMS = 14

# Registered evaluation population (wave4 overlap).
N_PERSONS_REGISTERED = 2058
N_WAVE13_COLUMNS = 761
N_WAVE4_COLUMNS = 127
N_CATALOG_QUESTIONS = 256

# Protocol sanity facts (section 1.7).
DEMO_UNIQUE_COMBOS = 2055
DEMO_UNIQUE_RATE = 0.9985
THEORETICAL_NN_TOP1 = 0.9985

# Survey slots in the human CSVs / submission matrix, not fixed products.
# A given QID9_* may be a different product (and price) for different people.
# The harness keys the 40 pricing items by these columns (locked behavior).
PRICING_QIDS: tuple[str, ...] = tuple(f"QID9_{i}" for i in range(1, 41))
N_PRICING_ITEMS = 40
BUY_CODE = 1
NOBUY_CODE = 2

# In-sample (table-estimation) vs out-of-sample evaluation sets.
INSAMPLE_N = 93
OOS_ALLOWED = frozenset({100, 1865, 1965})

PRIMARY_TRUTH_WAVE = "wave3"
SECONDARY_TRUTH_WAVE = "wave4"

# G1 pass thresholds: preregistered default = half of human-retest attainment.
# Changing these requires a reason and a rerun of all 7 unit rows.
GATE_THRESHOLD = 50.0
PLACEBO_SR_MAX = 10.0
R_FLOOR = 0.0

# Verified anchors for the registered oos100 / wave3 pricing card.
# These are definitional checks, not numbers to hard-code as the only anchors.
# Other cohorts must recompute anchors from that cohort's human retest.
OOS100_WAVE3_ANCHORS = {
    "sample": "oos100",
    "truth_wave": "wave3",
    "dmu_ceiling": 0.01425,
    "dmu_floor": 0.44225,
    "r_ceiling": 0.8540,
    "r_floor": 0.0,
    "sdr_ceiling": 1.0404,
}

BOOTSTRAP_SEED = 42
N_BOOTSTRAP = 1000
FISHER_Z_Z = 1.959963984540054  # ~95%

PERSONA_ALLOWED_FIELDS = ("wave1_3_persona_json", "wave1_3_persona_text")
PERSONA_FORBIDDEN_FIELDS = (
    "full_persona",
    "wave4_Q_wave4_A",
    "wave4_persona",
)

# Pre-registered G3a within-subject pairs (catalog BlockName).
# Each pair is (name, condition_a, condition_b, preferred_columns).
# Columns are filled from the catalog at load time when possible.
G3A_MANIPULATIONS = (
    {
        "name": "Anchoring African countries high/low",
        "blocks": ("Anchoring - African countries high", "Anchoring - African countries low"),
        "estimate_qids": ("QID166", "QID164"),
    },
    {
        "name": "Anchoring redwood high/low",
        "blocks": ("Anchoring - redwood high", "Anchoring - redwood low"),
        "estimate_qids": ("QID170", "QID168"),
    },
    {
        "name": "Disease gain/loss",
        "blocks": ("Disease - gain", "Disease-loss"),
        "estimate_qids": (),  # resolved from catalog BlockName
    },
    {
        "name": "Sunk cost yes/no",
        "blocks": ("Sunk cost - yes", "Sunk cost - no"),
        "estimate_qids": ("QID182", "QID181"),
    },
    {
        "name": "Allais 1/2",
        "blocks": ("Allais Form 1", "Allais Form 2"),
        "estimate_qids": ("QID192",),
    },
    {
        "name": "Proportion dominance 1",
        "blocks": ("Proportion dominance 1A", "Proportion dominance 1B"),
        "estimate_qids": (),
    },
    {
        "name": "Proportion dominance 2",
        "blocks": ("Proportion dominance 2A", "Proportion dominance 2B"),
        "estimate_qids": (),
    },
    {
        "name": "Base-rate 30/70",
        "blocks": ("Base-rate 30 engineers", "Base-rate 70 engineers"),
        "estimate_qids": ("QID154",),
    },
    {
        "name": "Less is More",
        "blocks": ("Less is More Gamble A", "Less is More Gamble B"),
        "estimate_qids": ("QID171",),
    },
    {
        "name": "WTA/WTP",
        "blocks": ("WTA/WTP Thaler problem - WTA certainty", "WTA/WTP Thaler problem - WTP certainty"),
        "estimate_qids": (),
    },
)

PRICE_PCTS = (0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200)
PRICE_ENDPOINTS = (0, 100, 200)

# Unit-test expected verdicts (section 7). Numbers are tied to named samples.
UNIT_EXPECTATIONS = {
    "all_nobuy": {"verdict": "fail", "layers": ("G0", "G1", "G2", "G3")},
    "item_mean_loo": {"verdict": "fail", "layers": ("G1", "G2"), "s_pos_expected": 100.0},
    "p0_table": {
        "verdict": "fail",
        "layers": ("G1", "G3"),
        "oos100_wave3": {"r": 0.106, "s_gate": 12.4, "derandomized_l1": 1.775},
        "s_gate_also_mentioned": 20.8,
    },
    "r1_refprice": {"verdict": "fail", "layers": ("G3",)},
    "arm_b_need_inject": {"verdict": "fail", "layers": ("G2",)},
    "d0_demographics_only": {"verdict": "fail", "layers": ("G0",)},
    "human_retest": {
        "verdict": "pass",
        "oos100_wave3_r": 0.854,
        "locked93_item_agree": 0.833,
        "s_gate": 100.0,
    },
}

FORBIDDEN_PHRASES = (
    "六指标综合评价",
    "TVD 0.0228 说明模型准",
    "SD 比 0.498 说明个体差异保留一半",
    "本 benchmark 总分",
    "阈值 50 是数据驱动最优",
    "93 人样本外验证",
    "Top-1 = 1.0 说明模型更准",
    "TVD 随样本量下降是泛化",
    "剥掉人口学才叫孪生",
    "G0 Top-1 高于随机即通过",
    "个体价格弹性已验证",
    "群体模拟已经能做好",
    "选对人以后模型就真实了",
)

FORBIDDEN_SUBSTRINGS = (
    "六指标综合评价",
    "本 benchmark 总分",
    "benchmark 总分",
    "综合得分",
    "数据驱动最优",
    "93 人样本外",
    "个体价格弹性已验证",
    "剥掉人口学才叫孪生",
    "选对人以后模型就真实了",
    "群体模拟已经能做好",
)
