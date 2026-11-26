"""Locked identifiers, block families, and model settings."""

from __future__ import annotations

DEMOGRAPHICS_BLOCK = "Demographics"
PRICING_BLOCK = "Product Preferences - Pricing"

CORE_WAVE13_BLOCKS = frozenset(
    {
        "Personality ",
        "Cognitive tests ",
        "Economic preferences ",
        "Forward Flow",
    }
)

WAVE4_ALWAYS_BLOCKS = frozenset(
    {
        PRICING_BLOCK,
        "Non-experimental heuristics and biases ",
        "False consensus ",
    }
)

BETWEEN_SUBJECT_FAMILIES: dict[str, tuple[str, ...]] = {
    "Anchoring African countries": (
        "Anchoring - African countries high",
        "Anchoring - African countries low ",
    ),
    "Anchoring redwood": (
        "Anchoring - redwood high",
        "Anchoring - redwood low",
    ),
    "Linda": ("Linda-conjunction", "Linda -no conjunction "),
    "Base-rate engineers": ("Base-rate 30 engineers ", "Base-rate 70 engineers"),
    "Disease framing": ("Disease-loss", "Disease - gain "),
    "Outcome bias": ("Outcome bias - success ", "Outcome bias - failure"),
    "Less is More": (
        "Less is More Gamble A ",
        "Less is More Gamble B ",
        "Less is More Gamble C ",
    ),
    "Proportion dominance 1": (
        "Proportion dominance 1A ",
        "Proportion dominance 1B",
        "Proportion dominance 1C",
    ),
    "Proportion dominance 2": (
        "Proportion dominance 2A",
        "Proportion dominance 2B ",
        "Proportion dominance 2C",
    ),
    "Sunk cost": ("Sunk cost - no", "Sunk cost - yes"),
    "Absolute vs relative": (
        "Absolute vs. relative - jacket",
        "Absolute vs. relative - calculator",
    ),
    "WTA/WTP Thaler": (
        "WTA/WTP Thaler - WTP noncertainty",
        "WTA/WTP Thaler problem - WTA certainty",
        "WTA/WTP Thaler problem - WTP certainty",
    ),
    "Allais": ("Allais Form 1", "Allais Form 2"),
    "Myside": ("Myside German", "Myside Ford"),
    "Probability matching": (
        "Probability matching vs. maximizing - Problem 1",
        "Probability matching vs. maximizing - Problem 2",
    ),
}

BLOCK_TO_FAMILY: dict[str, str] = {
    block: family
    for family, blocks in BETWEEN_SUBJECT_FAMILIES.items()
    for block in blocks
}

# Original Twin2K administration order (persona JSON, then wave4 JSON family order).
# The wave4 family sequence is identical for all 93 people; only the condition inside
# each family changes.
SURVEY_BLOCK_ORDER: tuple[str, ...] = (
    "Personality ",
    "Cognitive tests ",
    "Economic preferences ",
    "Forward Flow",
    "False consensus ",
    "Base-rate engineers",
    "Disease framing",
    "Linda",
    "Outcome bias",
    "Anchoring African countries",
    "Anchoring redwood",
    "Less is More",
    "Proportion dominance 1",
    "Proportion dominance 2",
    "Sunk cost",
    "Absolute vs relative",
    "WTA/WTP Thaler",
    "Allais",
    "Myside",
    "Probability matching",
    "Non-experimental heuristics and biases ",
    "Product Preferences - Pricing",
)

DEMO_QIDS: tuple[str, ...] = (
    "QID11",
    "QID12",
    "QID13",
    "QID14",
    "QID15",
    "QID16",
    "QID17",
    "QID18",
    "QID19",
    "QID20",
    "QID21",
    "QID22",
    "QID23",
    "QID24",
)

# Historical official settings, confirmed from cache keys.
OFFICIAL_MODELS: tuple[dict[str, object], ...] = (
    {"id": "gemini-3.8-flash", "temperature": 0.0},
    {"id": "claude-opus-5-5", "temperature": 0.0},
    {"id": "gemini-3.5-flash", "temperature": 0.0},
    {"id": "gemini-3.5-flash-lite", "temperature": 0.0},
    {"id": "gpt-5.6-sol", "temperature": 1.0},
    {"id": "deepseek-v4-flash", "temperature": 0.0},
    {"id": "MiniMax-M3.1-Flash", "temperature": 0.0},
    {"id": "deepseek-flash", "temperature": 0.0},
)

PAUSED_MODELS: frozenset[str] = frozenset({"glm-5.3", "glm-5.3-flash", "glm-5.3-flashx", "glm-5.2"})
UNAUTHORIZED_MODELS: frozenset[str] = frozenset({"gpt-6-sol", "gpt-6-astra", "gpt-6-luna", "gpt-6.1-sol"})

EXPECTED_SAMPLE_SHA256 = "abc05542a2672196a1f1a3e1d563404d08a92c96e87a7ca568a8bbb12689dbfd"
EXPECTED_PID_SHA256 = "1cc285675f150296f4a494f9d52df94b478eee0597ce72d174299e5c470c6fe4"
EXPECTED_CARDS_SHA256 = "238a6c65fcb7af47d935fd8756072d466c2cdf18fe54ff010f6f36401f83fc71"
EXPECTED_OUTCOMES_SHA256 = "c25aadbcde7c5b462d4316ad463f1e3dd3aef75219faf9b58a18f5358be03109"

CARD_VERSION = "basic-info-v2"
SAMPLE_SIZE = 93
SAMPLE_SEED = 42

# Keep each instrument together. 45 fits the largest single instrument (BFI-44).
DEFAULT_MAX_ITEMS_PER_BATCH = 45

SYSTEM_PROMPT = (
    "You answer as the person in the persona card. The card is copied from a survey. "
    "Do not add a life history. Reply with one JSON object and no other text:\n"
    '{"answers":[{"question_id":"...","answer":"..."}]}\n'
    "Copy each question_id exactly. Put only the answer in answer."
)

PRICING_YES = "Yes, I would purchase the product"
PRICING_NO = "No, I would not purchase the product"
PRICING_ALIASES = {
    "yes": PRICING_YES,
    "y": PRICING_YES,
    "would purchase": PRICING_YES,
    "purchase": PRICING_YES,
    "buy": PRICING_YES,
    "true": PRICING_YES,
    "no": PRICING_NO,
    "n": PRICING_NO,
    "would not purchase": PRICING_NO,
    "would not": PRICING_NO,
    "not purchase": PRICING_NO,
    "false": PRICING_NO,
}
