import json
import shutil

import pytest

from testmigrate.cli import main
from testmigrate.config import load_config
from testmigrate.output import write_outputs
from testmigrate.pipeline import migrate
from testmigrate.verify import verify
from conftest import CONFIG, ROOT, SAMPLE


def test_sample_counts(result):
    assert result.source_rows == 22
    assert len(result.cases) == 18 and len(result.rejects) == 4
    assert len(result.cases) + len(result.rejects) == result.source_rows


def test_rejects_have_row_numbers_and_reasons(result):
    reasons = {r["row_no"]: r["reason"] for r in result.rejects}
    assert reasons == {11: "missing title", 12: "missing legacy ID", 13: "no steps",
                       15: "duplicate legacy ID (first seen on row 2)"}


def test_duplicate_id_keeps_the_first_row(by_key):
    assert by_key["LEG-1001"]["name"] == "Log in with valid credentials"


def test_different_separators_share_one_folder(result, by_key):
    assert by_key["LEG-1004"]["folder_id"] == by_key["LEG-1005"]["folder_id"] == by_key["LEG-1006"]["folder_id"]
    assert len(result.folders) == 8


def test_folder_ids_are_deterministic(config):
    a, b = migrate(SAMPLE, config), migrate(SAMPLE, config)
    assert a.folders == b.folders and a.cases == b.cases


def test_html_and_entities_are_cleaned_in_output(by_key):
    assert by_key["LEG-1003"]["name"] == "Log in & stay signed in"
    assert by_key["LEG-1003"]["steps"][1]["action"] == "Tick Remember me"


def test_unicode_survives(by_key):
    assert "crème brûlée" in by_key["LEG-1017"]["name"]


def test_duplicate_names_in_a_folder_warn(result):
    assert any(i.code == "W210" and i.legacy_id == "LEG-1009" for i in result.issues)


def test_missing_required_column_is_an_error(tmp_path, config):
    f = tmp_path / "bad.csv"
    f.write_text("ID,Title\nA,B\n")
    with pytest.raises(ValueError, match="Steps"):
        migrate(f, config)


@pytest.fixture
def written(tmp_path, result, config):
    write_outputs(result, tmp_path)
    return tmp_path


def test_verify_passes_on_untouched_output(written, config):
    assert verify(SAMPLE, config, written) == []


def edit_json(path, fn):
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_verify_catches_a_lost_test_case(written, config):
    edit_json(written / "migrated_test_cases.json", lambda d: d["test_cases"].pop())
    problems = verify(SAMPLE, config, written)
    assert any("count mismatch" in p for p in problems) and any("neither migrated nor rejected" in p for p in problems)


def test_verify_catches_a_lost_step(written, config):
    edit_json(written / "migrated_test_cases.json", lambda d: d["test_cases"][0]["steps"].pop())
    assert any("source has 3 steps, output has 2" in p for p in verify(SAMPLE, config, written))


def test_verify_catches_duplicates_and_bad_folder(written, config):
    def tamper(d):
        d["test_cases"].append(dict(d["test_cases"][0]))
        d["test_cases"][1]["folder_id"] = "F999"
    edit_json(written / "migrated_test_cases.json", tamper)
    problems = verify(SAMPLE, config, written)
    assert any("more than once" in p for p in problems) and any("unknown folder" in p for p in problems)


def test_verify_catches_unmapped_priority(written, config):
    edit_json(written / "migrated_test_cases.json", lambda d: d["test_cases"][0].update(priority="urgent"))
    assert any("not in the mapping" in p for p in verify(SAMPLE, config, written))


ARGS = ["--input", str(SAMPLE), "--config", str(CONFIG)]


def test_cli_dry_run_writes_nothing(tmp_path):
    msgs = []
    assert main(["migrate", *ARGS, "--out", str(tmp_path / "o"), "--dry-run"], out=msgs.append) == 0
    assert not (tmp_path / "o").exists() and "dry run" in msgs[0]


def test_cli_migrate_writes_files_and_verifies(tmp_path):
    out = tmp_path / "o"
    assert main(["migrate", *ARGS, "--out", str(out)], out=lambda s: None) == 0
    assert {p.name for p in out.iterdir()} == {"migrated_test_cases.json", "rejects.csv", "migration_report.md"}
    assert "All checks passed" in (out / "migration_report.md").read_text()


def test_cli_strict_fails_when_rows_are_rejected(tmp_path):
    assert main(["migrate", *ARGS, "--out", str(tmp_path), "--strict"], out=lambda s: None) == 1


def test_cli_verify_command(tmp_path):
    main(["migrate", *ARGS, "--out", str(tmp_path)], out=lambda s: None)
    assert main(["verify", *ARGS, "--out", str(tmp_path)], out=lambda s: None) == 0
    edit_json(tmp_path / "migrated_test_cases.json", lambda d: d["test_cases"].pop())
    assert main(["verify", *ARGS, "--out", str(tmp_path)], out=lambda s: None) == 1


def test_cli_bad_input_returns_2(tmp_path, capsys):
    assert main(["migrate", "--input", str(tmp_path / "nope.csv"), "--config", str(CONFIG)], out=lambda s: None) == 2
    assert "error" in capsys.readouterr().err


def test_config_requires_core_columns(tmp_path):
    bad = tmp_path / "c.json"
    bad.write_text(json.dumps({"columns": {"id": "ID"}}))
    with pytest.raises(ValueError, match="title"):
        load_config(bad)
