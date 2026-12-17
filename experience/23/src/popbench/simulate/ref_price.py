"""Reference-price sentences for the two-option pricing stem.

R1 and R2 name a regular price; R0 is a length-matched filler. The persona
card is not edited. Insertion matches the need-dose position: one space after
the price clause, then the locked sentence, which already ends with a space.
"""

from __future__ import annotations

import re
import statistics
from collections import defaultdict
from collections.abc import Mapping, Sequence
from decimal import Decimal

from popbench.evaluate.stimulus import parse_stimulus
from popbench.simulate.need_inject import TWO_OPTION_BLOCK, buy_code, parse_two_option

R0_SENTENCE = "It sits on the shelf in its aisle. "
R0_LENGTH = 35
R1_LENGTHS = (33, 34)
R2_LENGTHS = (35, 37)
REF_ARMS = ("R1", "R2", "R0")
PRICE_CLAUSE = re.compile(r"The product is priced at: \$\d+\.\d{2}\.")
_PRICE_THEN_QUESTION = re.compile(
    r"(The product is priced at: \$\d+\.\d{2}\.) Would you or would you not purchase this product\?"
)
REGULAR_PRICE_MIN = Decimal("0.88")
REGULAR_PRICE_MAX = Decimal("29.99")
CV_MEDIAN_MAX = 0.01
N_PRODUCTS = 40


def percent_of_usual(tier: int) -> int:
    """P = tier x 20, an integer with no decimal."""
    return int(tier) * 20


def r1_sentence(regular_price: Decimal | float | str) -> str:
    value = Decimal(str(regular_price)).quantize(Decimal("0.01"))
    return f"Its regular price here is ${value:.2f}. "


def r2_sentence(tier: int) -> str:
    return f"It sells at {percent_of_usual(tier)}% of its usual price. "


def ref_sentence(
    ref_arm: str,
    *,
    regular_price: Decimal | float | str | None = None,
    tier: int | None = None,
) -> str:
    """Return the locked sentence, including the final period and trailing space."""
    if ref_arm == "R0":
        if len(R0_SENTENCE) != R0_LENGTH:
            raise ValueError(f"R0 length is {len(R0_SENTENCE)}, required {R0_LENGTH}")
        return R0_SENTENCE
    if ref_arm == "R1":
        if regular_price is None:
            raise ValueError("R1 needs regular_price")
        sentence = r1_sentence(regular_price)
        if len(sentence) not in R1_LENGTHS:
            raise ValueError(f"R1 length is {len(sentence)}, required {R1_LENGTHS[0]}-{R1_LENGTHS[1]}")
        if "$" not in sentence:
            raise ValueError("R1 must keep the $")
        return sentence
    if ref_arm == "R2":
        if tier is None:
            raise ValueError("R2 needs tier")
        sentence = r2_sentence(int(tier))
        if not (R2_LENGTHS[0] <= len(sentence) <= R2_LENGTHS[1]):
            raise ValueError(f"R2 length is {len(sentence)}, required {R2_LENGTHS[0]}-{R2_LENGTHS[1]}")
        return sentence
    raise ValueError(f"unknown ref arm {ref_arm!r}")


def implied_regular(price: object, tier: int) -> float:
    if int(tier) <= 0:
        raise ValueError("tier=0 is not used for the regular price")
    return float(price) / (int(tier) * 20 / 100)


def _implied_by_product(triplets: Sequence[Mapping[str, object]]) -> dict[str, list[float]]:
    implied: dict[str, list[float]] = defaultdict(list)
    for row in triplets:
        tier = int(row["tier"])
        if tier <= 0:
            continue
        implied[str(row["product_id"])].append(implied_regular(row["price"], tier))
    return implied


def compute_regular_prices(triplets: Sequence[Mapping[str, object]]) -> dict[str, Decimal]:
    """Median implied regular price per product, rounded to two decimals."""
    regular: dict[str, Decimal] = {}
    for product, values in _implied_by_product(triplets).items():
        regular[product] = Decimal(str(round(statistics.median(values), 2))).quantize(Decimal("0.01"))
    return regular


def regular_price_diagnostics(triplets: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for product, values in sorted(_implied_by_product(triplets).items()):
        mean = statistics.mean(values)
        sd = statistics.stdev(values) if len(values) > 1 else 0.0
        cv = sd / mean if mean else float("inf")
        regular = Decimal(str(round(statistics.median(values), 2))).quantize(Decimal("0.01"))
        rows.append(
            {
                "cv": cv,
                "max_implied": max(values),
                "mean": mean,
                "min_implied": min(values),
                "n_obs": len(values),
                "product_id": product,
                "regular_price": regular,
                "sd": sd,
            }
        )
    return rows


def validate_regular_prices(triplets: Sequence[Mapping[str, object]]) -> dict[str, Decimal]:
    """Stop before any API call if the locked regular prices fail the protocol checks."""
    diagnostics = regular_price_diagnostics(triplets)
    if len(diagnostics) != N_PRODUCTS:
        raise ValueError(f"expected {N_PRODUCTS} products, found {len(diagnostics)}")
    prices = [row["regular_price"] for row in diagnostics]
    lo, hi = min(prices), max(prices)
    if lo < REGULAR_PRICE_MIN or hi > REGULAR_PRICE_MAX:
        raise ValueError(
            f"regular prices {lo}-{hi} are outside ${REGULAR_PRICE_MIN}-${REGULAR_PRICE_MAX}"
        )
    median_cv = statistics.median(float(row["cv"]) for row in diagnostics)
    if median_cv >= CV_MEDIAN_MAX:
        raise ValueError(f"median sd/mean of implied R is {median_cv}, required < {CV_MEDIAN_MAX}")
    return {str(row["product_id"]): row["regular_price"] for row in diagnostics}


def inject_ref(
    stem: str,
    ref_arm: str,
    *,
    regular_price: Decimal | float | str | None = None,
    tier: int | None = None,
) -> str:
    """Insert one locked sentence between the price and ``Would you``."""
    match = _PRICE_THEN_QUESTION.search(stem)
    if match is None:
        raise ValueError("pricing stem has no price immediately before the purchase question")
    if stem[match.end(1)] != " ":
        raise ValueError("expected one space between the price and the question")
    sentence = ref_sentence(ref_arm, regular_price=regular_price, tier=tier)
    injected = stem[: match.end(1)] + " " + sentence + stem[match.end(1) + 1 :]
    if injected.count(sentence) != 1:
        raise ValueError("reference sentence must appear exactly once")
    if len(PRICE_CLAUSE.findall(injected)) != 1:
        raise ValueError("price clause must appear exactly once")
    mid = injected[match.start(1) : injected.index("Would you")]
    if "\n" in mid:
        raise ValueError("insertion must not add a newline between the price and Would you")
    if not injected.endswith("\n"):
        injected += "\n"
    return injected + "\n" + TWO_OPTION_BLOCK


def annotate_ref_price(
    rows: Sequence[Mapping[str, object]],
    items_by_question: Mapping[str, Mapping[str, object]],
    triplets: Mapping[tuple[str, str], Mapping[str, object]],
    regular_prices: Mapping[str, Decimal],
    *,
    ref_arm: str,
    full_raw: str,
) -> list[dict[str, object]]:
    """Attach the locked triplet, regular price, and the arm sentence. Unmapped rows stay."""
    annotated: list[dict[str, object]] = []
    for row in rows:
        question_id = str(row["question_id"])
        subject_id = str(row["subject_id"])
        locked = triplets.get((subject_id, question_id))
        if locked is None:
            raise ValueError(f"{subject_id} {question_id} is not in the locked triplets")
        item = items_by_question[question_id]
        stimulus = parse_stimulus(str(item.get("question_text") or ""))
        if stimulus is None:
            raise ValueError(f"{question_id} is not a locked pricing stimulus")
        product_id = str(locked["product_id"])
        price = str(locked["price"])
        if str(stimulus["product"]) != product_id or f"{stimulus['price_usd']:.2f}" != price:
            raise ValueError(f"{subject_id} {question_id} does not match the locked triplet")
        if product_id not in regular_prices:
            raise ValueError(f"{product_id} has no regular price")
        regular = regular_prices[product_id]
        sentence = ref_sentence(ref_arm, regular_price=regular, tier=int(locked["tier"]))
        answer_text = "" if row.get("answer") is None else str(row.get("answer"))
        parse_error = row.get("parse_error")
        if parse_error:
            parsed = None
            reason: str | None = str(parse_error)
            raw_text = answer_text or full_raw
        else:
            parsed = parse_two_option(answer_text)
            reason = None if parsed is not None else "not a unique match to one held-out option"
            raw_text = answer_text
        annotated.append(
            {
                "answer": answer_text,
                "buy": buy_code(parsed),
                "dataset": row["dataset"],
                "model": row["model"],
                "parse_error": parse_error,
                "parsed_choice": parsed,
                "pid": subject_id,
                "price": price,
                "product_id": product_id,
                "question_id": question_id,
                "raw_text": raw_text,
                "ref_arm": ref_arm,
                "regular_price": f"{Decimal(str(regular)):.2f}",
                "sentence": sentence,
                "subject_id": subject_id,
                "tier": int(locked["tier"]),
                "unmapped_reason": reason,
            }
        )
    return annotated
