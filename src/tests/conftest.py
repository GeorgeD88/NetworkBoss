"""
Shared pytest fixtures for NetworkBoss tests.
Anything defined here is auto-available to every test in this directory,
*without needing imports!*
"""
import pytest
from datetime import datetime

from storage.database import SQLiteStore
from storage.models import Device, DeviceSighting, ScanResult
from helpers import make_device, make_sighting, make_scan

# NOTE: fixtures are useful for things that get *built* and *cleaned up*
# e.g. database connections, temp files, objects with setup logic


@pytest.fixture
def db(tmp_path) -> SQLiteStore:  # NOTE: tmp_path is a built-in fixture
    """ Fresh SQLiteStore backed by a temp file; schema initialized. """
    db_path = str(tmp_path / "test.db")
    store = SQLiteStore(db_path=db_path)
    return store
    # tmp_path is auto-cleaned by pytest after the test

@pytest.fixture
def device() -> Device:  # bare noun is nicer, and forces local variables to have descriptive names
    """ A fully-populated Device for save/retrieve tests. """
    return make_device()

@pytest.fixture
def sighting() -> DeviceSighting:
    """ A DeviceSighting matching sample device's MAC, for cross-table tests. """
    return make_sighting()

@pytest.fixture
def scan(sighting) -> ScanResult:
    """ A ScanResult containing the sample sighting as its sole sighting. """
    return make_scan(sightings=[sighting])
