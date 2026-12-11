from pathlib import Path

import pytest

from testmigrate.config import load_config
from testmigrate.pipeline import migrate

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "sample_data" / "legacy_export.csv"
CONFIG = ROOT / "config" / "mapping.json"


@pytest.fixture
def config():
    return load_config(CONFIG)


@pytest.fixture
def result(config):
    return migrate(SAMPLE, config)


@pytest.fixture
def by_key(result):
    return {c["external_key"]: c for c in result.cases}
