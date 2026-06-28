"""
Tests for database component (SQLiteStore),
testing this specific module, separate from project.
"""
import pytest
from storage.models import Device, DeviceSighting, ScanResult
from helpers import (
    make_device, make_sighting, make_scan,
    populate_db_devices, populate_db_sightings,
    filler_macs, filler_ips, filler_sightings)
from datetime import datetime, timedelta
from utils import datetime_iso
import sqlite3  # for exceptions

# MAC of device that definitely doesn't exist in db
MISSING_MAC = "FF:FF:FF:FF:FF:FF"
MISSING_SCAN = 420  # scan id


# !! NOTE: Docstrings on tests are rare in practice; save prose for comments on non-obvious lines.

""" Every test follows the same shape:
arrange (build objects, insert) → act (call the function) → assert (check the result)
That three-step rhythm is called AAA (Arrange-Act-Assert) - the standard unit test structure

REMEMBER - AAA:
1. Arrange  (build objects, insert)
2. Act      (call the function)
3. Assert   (check the result)

NOTE: sometimes we assert on arrange stuff as a setup guard.
"""
# TODO: try out assert messages! e.g. assert a % 2 == 0, "value was odd, should be even"


# === Device CRUD ===

# == Testing Device Creates ==
def test_create_device(db, device): ...

def test_create_duplicate_device_raises(db, device):
    db.create_device(device)
    with pytest.raises(sqlite3.IntegrityError):
        # using the same MAC, primary key violation
        db.create_device(device)

# == Testing Device Reads ==
def test_exists_device(db, device):
    assert db.exists_device(MISSING_MAC) is False  # test nonexistent device on empty db

    # -- Arrange
    populate_db_devices(existing_db=db, macs=filler_macs(3))
    db.create_device(device)
    mac_addr = device.mac_address

    # -- Act & Assert
    assert db.exists_device(mac_addr) is True
    assert db.exists_device(MISSING_MAC) is False  # test nonexistent device on populated db

def test_is_device_connected(db, device):
    # -- Arrange
    db.create_device(device)
    mac_addr = device.mac_address

    # -- Act & Assert
    db.set_device_connected(mac_addr, False)
    assert db.is_device_connected(mac_addr) is False
    db.set_device_connected(mac_addr, True)
    assert db.is_device_connected(mac_addr) is True
    assert db.is_device_connected(MISSING_MAC) is False  # test nonexistent device

def test_get_device(db, device):
    ...
    assert db.exists_device(MISSING_MAC) is False  # test before adding device

def test_get_connected_and_disconnected_devices(db): ...

# == Testing Device Updates ==
def test_device_trigger_protect_first_seen(db, device):
    """ Tests the protect_first_seen trigger of devices table; enforces first_seen immutability by rejecting any UPDATE touching first_seen. """
    """ The protect_first_seen trigger rejects any UPDATE touching first_seen; devices table trigger. """  # TODO: decide on docstring
    db.create_device(device)  # -- arrange
    assert db.exists_device(device.mac_address)  # setup guard

    raw = sqlite3.connect(db.db_path)  # bypass API
    try:
        with pytest.raises(sqlite3.IntegrityError):  # -- assert
            # -- act
            raw.execute("UPDATE devices SET first_seen = ? WHERE mac_address = ?",
                        (datetime_iso(), device.mac_address))
            # Exception fires during `execute`, no `commit` needed
    finally:
        raw.close()

def test_update_device(db):
    """ Some fields get new value while some get None to coalesce. """
    # -- Arrange
    original = make_device(
        hostname="matrix-server",
        vendor="HP",
        os="Ubuntu",
        device_type="desktop"
        # remaining fields have defaults
    )
    db.create_device(original)

    future = datetime_iso(delta=timedelta(seconds=33))
    updated_input = make_device(
        # factory provides same default MAC
        ip_address="10.0.0.99",     # new value
        hostname=None,              # test coalesce -> keep "matrix-server"
        vendor="Apple",             # overwrite
        os=None,
        device_type="mobile",
        first_seen=future,          # should be ignored, regardless of input
        last_seen=future,           # new timestamp
        session_start=None,         # coalesce -> keep original
        currently_connected=False   # overwrite
    )

    # -- Act
    db.update_device(updated_input)
    result = db.get_device(original.mac_address)

    # -- Assert
    # Updated fields: take new value
    assert result.ip_address == "10.0.0.99"
    assert result.vendor == "Apple"
    assert result.device_type == "mobile"
    assert result.last_seen == future
    assert result.currently_connected is False

    # COALESCE fields: keep original when new is None
    assert result.hostname == "matrix-server"
    assert result.os == "Ubuntu"
    assert result.session_start == original.session_start

    # Immutable: first_seen never changes
    assert result.first_seen == original.first_seen

def test_update_device_all_new(db):
    """ Every updatable field gets a new value; nothing coalesces. """
    # -- Arrange
    original = make_device(hostname="old", vendor="old", os="old", device_type="old")
    db.create_device(original)

    # -- Act
    future = datetime_iso(delta=timedelta(seconds=30))
    db.update_device(make_device(
        ip_address="10.0.0.99", hostname="new hostname", vendor="new vendor",
        os="new os", device_type="new device_type", last_seen=future,
        session_start=future, currently_connected=False,
    ))
    result = db.get_device(original.mac_address)

    # -- Assert: all values match updated device
    assert result.ip_address == "10.0.0.99"
    assert result.hostname == "new hostname"  # ensure correct field was updated
    assert result.vendor == "new vendor"
    assert result.os == "new os"
    assert result.device_type == "new device_type"
    assert result.first_seen == original.first_seen  # still immutable
    assert result.last_seen == future
    assert result.session_start == future
    assert result.currently_connected is False

def test_update_device_all_coalesce(db):
    """ Every COALESCE field gets None; all should preserve originals. """
    # -- Arrange
    original = make_device(hostname="keep", vendor="keep", os="keep", device_type="keep")
    db.create_device(original)

    # -- Act
    db.update_device(make_device(  # set COALESCE fields to null
        ip_address=None, hostname=None, vendor=None,
        os=None, device_type=None, session_start=None,
    ))
    result = db.get_device(original.mac_address)

    # -- Assert: all COALESCE fields preserved original values
    assert result.ip_address == original.ip_address
    assert result.hostname == "keep"
    assert result.vendor == "keep"
    assert result.os == "keep"
    assert result.device_type == "keep"
    assert result.session_start == original.session_start

def test_set_device_connected(db, device):
    # -- Arrange
    db.create_device(device)
    mac = device.mac_address

    # -- Act & Assert
    db.set_device_connected(mac, False)
    assert db.is_device_connected(mac) is False
    db.set_device_connected(mac, True)
    assert db.is_device_connected(mac) is True

    db.set_device_connected(mac, 1)
    assert db.is_device_connected(mac) is True
    db.set_device_connected(mac, 0)
    assert db.is_device_connected(mac) is False

def test_set_device_connected_rejects_invalid_value(db, device):
    db.create_device(device)
    for bad in (None, 5, 'string value'):
        with pytest.raises(sqlite3.IntegrityError):
            db.set_device_connected(device.mac_address, bad)

def test_set_device_connected_missing_device_raises(db):
    with pytest.raises(ValueError):  # MAC value does not exist
        db.set_device_connected(MISSING_MAC, True)

def test_mark_devices_disconnected(db): ...

# == Testing Device Deletes ==
def test_delete_device(db, device):
    # -- Arrange
    mac_addr = device.mac_address
    db.create_device(device)
    assert db.exists_device(mac_addr) is True  # guard: setup/arrange successful

    db.delete_device(mac_addr)  # -- act
    assert db.exists_device(mac_addr) is False  # -- assert it's truly gone after deletion

def test_delete_nonexistent_device(db):
    db.delete_device(MISSING_MAC)  # shouldn't raise - silently no-op

# == Mixed Device Testing ==
def test_create_and_get_device(db): ...             # ??? ✅


# === Scan CRUD ===

# == Testing Scan Creates ==
def test_create_scan(db):
    # -- Arrange
    scan = make_scan(sightings=filler_sightings(5))
    device_count = len(scan.sightings)

    # -- Act
    scan_id = db.create_scan(scan)

    # -- Assert: create_scan returns a usable identifier (not: None, -1, 0)
    assert isinstance(scan_id, int) and scan_id > 0

    # -- Assert: verify fields
    retrieved = db.get_scan(scan_id)
    assert retrieved is not None  # verifying successful create
    assert retrieved.timestamp == scan.timestamp
    assert retrieved.scan_duration_ms == scan.scan_duration_ms
    assert db.get_scan_device_count(scan_id) == device_count

def test_create_scan_empty(db):
    scan_id = db.create_scan(make_scan())  # default: no sightings
    retrieved = db.get_scan(scan_id)

    # Verify successful creation of scan with no sightings
    assert retrieved is not None

def test_create_scan_autoincrements(db):
    # Sequential ids on a fresh DB
    ids = [db.create_scan(make_scan()) for _ in range(6)]
    assert ids == [1, 2, 3, 4, 5, 6]  # ids start at 1 & are sequential

    # Delete some and create more
    for victim in (ids[0], ids[2], ids[4]):
        db.delete_scan(victim)  # -- arrange
    new_ids = [db.create_scan(make_scan()) for _ in range(3)]  # -- act

    # New ids never reuse a deleted id, never collide with a surviving one
    assert set(new_ids).isdisjoint(ids)
    assert min(new_ids) > max(ids)  # ids strictly climb - the AUTOINCREMENT guarantee

def test_create_scan_with_sightings(db): ...

# == Testing Scan Reads ==
def test_get_scan(db, scan):
    assert db.get_scan(MISSING_SCAN) is None  # test nonexistent scan on empty db

    scan_id = db.create_scan(scan)  # -- arrange
    retrieved = db.get_scan(scan_id)  # -- act

    # -- Assert
    assert retrieved is not None
    assert retrieved.scan_id == scan_id
    assert retrieved.timestamp == scan.timestamp
    assert retrieved.scan_duration_ms == scan.scan_duration_ms
    # get_scan does not retrieve device count

    assert db.get_scan(MISSING_SCAN) is None  # test nonexistent scan on populated db

# == Testing Scan Updates ==

# == Testing Scan Deletes ==

# == Mixed Scan Testing ==


# === Sighting CRUD ===

# == Testing Sighting Creates ==
def test_create_sighting(db):
    sighting = make_sighting()  # TODO: fully populate the object, then confirm all fields make round-trip
    ...

# == Testing Sighting Reads ==
def test_exists_sighting(db, sighting):
    assert not db.exists_sighting(MISSING_SCAN, MISSING_MAC)  # test nonexistent sighting on empty db

    # -- Arrange
    macs = filler_macs(3)
    mac_ips = zip(macs, filler_ips(3))
    scan_id = db.create_scan(make_scan())
    populate_db_sightings(existing_db=db, macs_ips=mac_ips, scan_id=scan_id)

    sighting.scan_id = scan_id
    db.create_device(make_device(dt=sighting.timestamp))  # to satisfy enforced foreign key
    db.create_sighting(sighting)

    # -- Act & Assert
    assert db.exists_sighting(scan_id, sighting.mac_address)
    assert not db.exists_sighting(MISSING_SCAN, MISSING_MAC)  # test nonexistent sighting on populated db

def test_get_sighting(db):
    # -- Arrange
    scan_id = db.create_scan(make_scan())  # need scan id for sighting's primary key
    sighting = make_sighting(hostname='John iPhone 17', os='iOS', scan_id=scan_id)
    db.create_device(sighting.to_device())  # device must exist for enforced foreign key
    # NOTE: not matching sighting details with scan (e.g. timestamp) - does not benefit the test
    db.create_sighting(sighting)

    # -- Act
    retrieved = db.get_sighting(scan_id, sighting.mac_address)

    # -- Assert: retrieved's fields match original inserted record
    assert retrieved is not None  # first assert of any get_* test is null-check

    assert retrieved.mac_address == sighting.mac_address
    assert retrieved.ip_address == sighting.ip_address
    assert retrieved.scan_id == sighting.scan_id
    assert retrieved.hostname == sighting.hostname
    assert retrieved.os == sighting.os

def test_get_sightings_for_scan(db): ...

def test_get_sightings_for_device(db): ...

# == Testing Sighting Updates ==

# == Testing Sighting Deletes ==

# == Mixed Sighting Testing ==


# === Composite ===
def test_save_scan_creates_new_device(db): ...

def test_save_scan_updates_existing_device(db): ...

def test_save_scan_marks_absent_disconnected(db): ...


# === Analytics ===
def test_device_counts(db): ...
