from demo_sim.parse import normalize_item_answer, parse_batch, parse_object
from demo_sim.constants import PRICING_NO, PRICING_YES, PRICING_BLOCK


def test_parse_object_strips_fence():
    raw = '```json\n{"answers":[{"question_id":"Q1","answer":"A"}]}\n```'
    payload, error = parse_object(raw)
    assert error is None
    assert payload["answers"][0]["question_id"] == "Q1"


def test_mavr_maps_selected_options_to_columns_and_keeps_unselected_empty():
    item = {
        "item_id": "QID126",
        "kind": "mc_multi",
        "block": "Personality ",
        "force_response": "ON",
        "options": ["I don't feel sad", "I feel sad", "I am sad all the time and I can't snap out of it", "I am so sad or unhappy that I can't stand it"],
        "csv_columns": ["QID126_1", "QID126_2", "QID126_3", "QID126_4"],
    }
    result = normalize_item_answer(item, ["I feel sad"])
    assert result["parse_error"] is None
    assert result["csv_values"]["QID126_1"] is None
    assert result["csv_values"]["QID126_2"] == "I feel sad"
    assert result["csv_values"]["QID126_3"] is None


def test_empty_multi_select_is_valid_not_missing():
    item = {
        "item_id": "QID126",
        "kind": "mc_multi",
        "block": "Personality ",
        "force_response": "ON",
        "options": ["A", "B"],
        "csv_columns": ["QID126_1", "QID126_2"],
    }
    result = normalize_item_answer(item, [])
    assert result["parse_error"] is None
    assert result["normalized_answer"] == []
    assert result["csv_values"] == {"QID126_1": None, "QID126_2": None}


def test_pricing_short_alias_maps_to_official_option():
    item = {
        "item_id": "QID9_1",
        "kind": "mc_single",
        "block": PRICING_BLOCK,
        "force_response": "ON",
        "options": [PRICING_YES, PRICING_NO],
        "csv_columns": ["QID9_1"],
    }
    result = normalize_item_answer(item, "Yes")
    assert result["normalized_answer"] == PRICING_YES


def test_slider_rejects_out_of_range():
    item = {
        "item_id": "QID154",
        "kind": "slider",
        "block": "Base-rate 70 engineers",
        "force_response": "ON",
        "range": {"Min": 0, "Max": 100},
        "csv_columns": ["QID154"],
    }
    result = normalize_item_answer(item, "150")
    assert result["parse_error"]


def test_optional_empty_is_allowed_when_force_response_off():
    item = {
        "item_id": "QID28_1",
        "kind": "matrix_row",
        "block": "Personality ",
        "force_response": "OFF",
        "scale": ["Disagree", "Agree"],
        "csv_columns": ["QID28_1"],
    }
    result = normalize_item_answer(item, "")
    assert result["parse_error"] is None


def test_parse_batch_flags_missing_ids():
    items = [
        {
            "item_id": "QID31",
            "kind": "mc_single",
            "block": "Personality ",
            "force_response": "ON",
            "options": ["A", "B"],
            "csv_columns": ["QID31"],
        }
    ]
    rows = parse_batch('{"answers":[]}', items)
    assert rows[0]["parse_error"].startswith("missing answer")
