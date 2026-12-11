import pytest

from testmigrate.config import Config
from testmigrate.mapper import map_row
from testmigrate.normalize import clean_text, parse_steps, split_folder, split_list


def test_clean_text_strips_html_and_entities():
    text, had_html = clean_text("1. Open<br>2. Tick <b>Remember me</b> &amp; log\u00a0in")
    assert text == "1. Open\n2. Tick Remember me & log in" and had_html


def test_clean_text_plain_text_is_not_flagged():
    assert clean_text("just text") == ("just text", False)
    assert clean_text(None) == ("", False)


def test_parse_numbered_steps_and_wrapped_lines():
    assert parse_steps("1. Open page\n2. Click\nthen wait\n3. Done") == ["Open page", "Click then wait", "Done"]


def test_parse_unnumbered_lines_are_separate_steps():
    assert parse_steps("Open the page\nCheck the list") == ["Open the page", "Check the list"]


def test_folder_separators_all_give_the_same_path():
    seps = [">", "/", "\\"]
    expected = ["Booking", "Seat selection"]
    for raw in ("Booking > Seat selection", "Booking/Seat selection", " Booking \\ Seat  selection "):
        assert split_folder(raw, seps) == expected
    assert split_folder("", seps) == []


def test_split_list_handles_commas_and_semicolons():
    assert split_list("A-1, A-2; A-3,") == ["A-1", "A-2", "A-3"]


COLS = {"id": "ID", "title": "Title", "section": "Section", "priority": "Priority", "type": "Type",
        "preconditions": "Pre", "steps": "Steps", "expected": "Exp", "refs": "Refs", "created_by": "By"}


@pytest.fixture
def cfg():
    return Config(columns=COLS, priority_map={"high": "high"}, type_map={"functional": "functional"},
                  max_title_length=20)


def row(**kw):
    base = {"ID": "X-1", "Title": "A title", "Section": "Area", "Priority": "High", "Type": "Functional",
            "Pre": "", "Steps": "1. Do it", "Exp": "1. Done", "Refs": "", "By": "me"}
    base.update(kw)
    return base


def codes(issues):
    return [i.code for i in issues]


def test_clean_row_has_no_issues(cfg):
    case, folder, issues = map_row(2, row(), cfg)
    assert issues == [] and folder == ["Area"] and case["steps"] == [{"index": 1, "action": "Do it", "expected": "Done"}]


def test_priority_and_type_mapping_is_case_insensitive(cfg):
    case, _, issues = map_row(2, row(Priority="HIGH", Type="FUNCTIONAL"), cfg)
    assert case["priority"] == "high" and issues == []


@pytest.mark.parametrize("overrides,code", [
    ({"ID": ""}, "E101"), ({"Title": ""}, "E102"), ({"Steps": ""}, "E103"),
])
def test_rejecting_issues_return_no_case(cfg, overrides, code):
    case, _, issues = map_row(2, row(**overrides), cfg)
    assert case is None and code in codes(issues)


def test_unmapped_priority_and_type_use_defaults_with_warnings(cfg):
    case, _, issues = map_row(2, row(Priority="Highest", Type="Exploratory"), cfg)
    assert case["priority"] == "medium" and case["type"] == "functional"
    assert {"W207", "W208"} <= set(codes(issues))


def test_long_title_is_truncated_with_warning(cfg):
    case, _, issues = map_row(2, row(Title="x" * 50), cfg)
    assert len(case["name"]) == 20 and case["name"].endswith("...") and "W202" in codes(issues)


def test_single_expected_goes_on_last_step(cfg):
    case, _, issues = map_row(2, row(Steps="1. a\n2. b\n3. c", Exp="All fine"), cfg)
    assert [s["expected"] for s in case["steps"]] == ["", "", "All fine"] and "W203" in codes(issues)


def test_missing_expected_warns(cfg):
    case, _, issues = map_row(2, row(Exp=""), cfg)
    assert case["steps"][0]["expected"] == "" and "W204" in codes(issues)


def test_extra_expected_results_are_merged_not_dropped(cfg):
    case, _, issues = map_row(2, row(Steps="1. a", Exp="1. one\n2. two\n3. three"), cfg)
    assert case["steps"][0]["expected"] == "one\ntwo\nthree" and "W205" in codes(issues)


def test_fewer_expected_than_steps_pads_blanks(cfg):
    case, _, issues = map_row(2, row(Steps="1. a\n2. b\n3. c", Exp="1. x\n2. y"), cfg)
    assert [s["expected"] for s in case["steps"]] == ["x", "y", ""] and "W205" in codes(issues)


def test_missing_section_goes_to_unsorted(cfg):
    _, folder, issues = map_row(2, row(Section=""), cfg)
    assert folder == ["Unsorted"] and "W209" in codes(issues)


def test_require_steps_can_be_turned_off(cfg):
    cfg.require_steps = False
    case, _, issues = map_row(2, row(Steps="", Exp=""), cfg)
    assert case is not None and case["steps"] == []
