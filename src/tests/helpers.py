from storage.database import SQLiteStore
from storage.models import Device, DeviceSighting, ScanResult
from utils import datetime_iso


# === Factories ===
def make_device(mac="AA:BB:CC:DD:EE:01", dt=None, **overrides) -> Device:
    if dt is None:
        dt = datetime_iso()
    defaults = dict(
        ip_address="192.168.1.10",
        first_seen=dt, last_seen=dt,
        session_start=dt, currently_connected=True,
    )
    defaults.update(overrides)
    return Device(mac_address=mac, **defaults)

def make_sighting(mac="AA:BB:CC:DD:EE:01", **overrides) -> DeviceSighting:
    defaults = dict(ip_address="192.168.1.10", timestamp=datetime_iso())
    defaults.update(overrides)
    return DeviceSighting(mac_address=mac, **defaults)

def make_scan(sightings=None, **overrides) -> ScanResult:
    defaults = dict(timestamp=datetime_iso(), scan_duration_ms=150)
    defaults.update(overrides)
    return ScanResult(sightings=sightings or [], **defaults)


# === Other ===
def populate_db_devices(existing_db: SQLiteStore, macs: list[str]):
    now = datetime_iso()
    for mac in macs:
        fake_device = make_device(
            mac=mac,
            first_seen=now,
            last_seen=now,
            session_start=now
        )
        existing_db.create_device(fake_device)

def populate_db_sightings(existing_db: SQLiteStore, macs_ips: list[tuple[str, str]], scan_id: int = None):
    # macs_ips: [('AB:CD', '192.168'), ('EF:GH', '127.0.0.1'), ...]
    for mac, ip in macs_ips:
        fake_sighting =  make_sighting(mac=mac, ip_address=ip, scan_id=scan_id)
        device = fake_sighting.to_device()
        existing_db.create_device(device)  # must populate device too for foreign key
        existing_db.create_sighting(fake_sighting)

def filler_macs(count: int) -> list[str]:
    """ Generates `count` guaranteed-unique fake MACs (limit of 255). """
    return [f"AA:00:00:00:00:{i:02X}" for i in range(1, count + 1)]
    # → ['AA:00:00:00:00:01', ... , 'AA:00:00:00:00:0N']

def filler_ips(count: int) -> list[str]:
    """ Generates `count` guaranteed-unique fake IPs (limit of TODO:). """
    return [f"192.168.86.{i}" for i in range(1, count + 1)]
    # → ['192.168.86.1', ... , '192.168.86.N']

def filler_sightings(count: int) -> list[DeviceSighting]:
    return [make_sighting(mac=mac) for mac in filler_macs(count)]