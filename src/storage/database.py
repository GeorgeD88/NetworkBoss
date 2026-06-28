r"""
            .-.
           /  /
          /. /
 )       /c\/
  (     /'\/
 )     /  /
(     /  /
 )   /  /
  ( /. /
   .`.'.Pru
   `'``

George Doujaiji - May 6, 2026
"""
from storage.base import DatabaseInterface
from storage.models import DeviceSighting, ScanResult, Device
import sqlite3  # SQL !! :D
from sqlite3 import Cursor  # for typing

from datetime import datetime, timedelta, timezone
import functools


class SQLiteStore(DatabaseInterface):

    def __init__(self, db_path: str = "networkboss.db"):  # also: overseer.db
        self.db_path = db_path
        self._init_db()

    # Decorator (1337 idea)
    def db_transaction(func):
        """ Decorator for cursor connection setup/teardown of database operations - reuses cursor if provided. """

        @functools.wraps(func)  # maintains the signature and docstring of passed function
        def wrapper(self, *args, cursor: sqlite3.Cursor = None, **kwargs):
            # Reuse existing cursor connection if provided (for atomic composite operations)
            if cursor is not None:
                if not isinstance(cursor, sqlite3.Cursor):
                    # This prevents caller from wrongly thinking they're performing atomic operations
                    raise TypeError(f"cursor must be sqlite3.Cursor, got {type(cursor)}")
                return func(self, cursor, *args, **kwargs)

            # Connection setup
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA foreign_keys = ON")  # enforce foreign keys!!
            cursor = conn.cursor()

            try:  # execute the SQL code
                result = func(self, cursor, *args, **kwargs)
                conn.commit()
                return result
            finally:  # clean up db connection
                cursor.close()
                conn.close()

        return wrapper

    # === Initialization ===
    @db_transaction
    def _init_db(self, cursor: Cursor):
        self._create_devices_table(cursor=cursor)
        self._create_scans_table(cursor=cursor)
        self._create_sightings_table(cursor=cursor)

    @db_transaction
    def _create_devices_table(self, cursor: Cursor):
        cursor.execute("""--sql
            CREATE TABLE IF NOT EXISTS devices (
                mac_address         TEXT PRIMARY KEY,       -- PRIMARY KEY is automatically NOT NULL and UNIQUE
                ip_address          TEXT,
                hostname            TEXT,
                vendor              TEXT,
                os                  TEXT,
                device_type         TEXT,

                -- time in ISO 8601 format
                first_seen          TEXT NOT NULL,          -- immutable, enforced by trigger defined below
                last_seen           TEXT NOT NULL,

                session_start       TEXT NOT NULL,
                currently_connected INTEGER NOT NULL DEFAULT 1  -- online/offline (boolean flag)
                                    CHECK(currently_connected IN (0, 1))
                -- is_stale = last_seen > 1 month (calculated in queries)
            )
        """)

        # Make first_seen column immutable using sql trigger
        cursor.execute("""--sql
            CREATE TRIGGER IF NOT EXISTS protect_first_seen -- trigger "rule" has a name
            BEFORE UPDATE OF first_seen ON devices          -- runs on attempted update of first_seen
            BEGIN
                SELECT RAISE(ABORT, 'first_seen is immutable');
            END
        """)

    @db_transaction
    def _create_scans_table(self, cursor: Cursor):
        cursor.execute("""--sql  -- scan events
            CREATE TABLE IF NOT EXISTS scans (
                -- AUTOINCREMENT prevents ID reuse from deleted rows,
                -- preserving large run-numbers even while purging old rows.
                scan_id             INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp           TEXT NOT NULL,      -- *start* time of scan
                scan_duration_ms    INTEGER,
                device_count        INTEGER NOT NULL
            )
        """)

    @db_transaction
    def _create_sightings_table(self, cursor: Cursor):
        cursor.execute("""--sql
            CREATE TABLE IF NOT EXISTS device_sightings (
                scan_id             INTEGER NOT NULL,
                mac_address         TEXT NOT NULL,      -- matches devices.mac_address (intentionally no FK)
                ip_address          TEXT NOT NULL,      -- if we saw device, we must have its IP
                hostname            TEXT,
                os                  TEXT,
                timestamp           TEXT NOT NULL,      -- copy of scans.timestamp - denormalized for query speed

                PRIMARY KEY (scan_id, mac_address),     -- each device appears once per scan
                FOREIGN KEY (scan_id) REFERENCES scans(scan_id) ON DELETE CASCADE  -- deleting scan deletes its sightings
                -- no FK on mac_address - sightings are raw observations, not device-dependent
            )
        """)


    # == Database Helpers ==
    def _row_to_device(self, row: tuple) -> Device:
        """ Builds Device object from a database row. """
        return Device(*row[:-1], currently_connected=bool(row[-1]))  # table columns match 1:1 dataclass fields

    def _row_to_scan(self, row: tuple) -> ScanResult:
        """ Builds ScanResult object from a database row. """
        # device_count (4th column) is discarded - a DB-only derived value, not a ScanResult field
        scan_id, timestamp, scan_duration_ms, _ = row
        return ScanResult(timestamp, scan_duration_ms, scan_id=scan_id)

    def _row_to_sighting(self, row: tuple) -> DeviceSighting:
        """ Builds DeviceSighting object from a database row. """
        scan_id, mac_address, ip_address, hostname, os, timestamp = row
        return DeviceSighting(mac_address, ip_address, hostname, os, timestamp, scan_id)

    def _qmark_placeholders(self, count: int) -> str:
        """ Builds a qmark placeholder string sized to `count` (like `?, ?, ?`). """
        return ', '.join(['?'] * count)


    # === Device Table CRUD Operations ===

    # == Create Operations ==
    @db_transaction
    def create_device(self, cursor: Cursor, device: Device):
        """ Inserts new device record. """
        cursor.execute("""--sql
            INSERT INTO devices (
                mac_address, ip_address, hostname, vendor, os, device_type,
                first_seen, last_seen, session_start, currently_connected
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            device.mac_address, device.ip_address, device.hostname,
            device.vendor, device.os, device.device_type, device.first_seen,
            device.last_seen, device.session_start, device.currently_connected
        ))

    # == Read Operations ==
    @db_transaction
    def exists_device(self, cursor: Cursor, mac_address: str) -> bool:
        """ Checks if device exists by MAC address. """
        # NOTE: use MAC as id, while Device object is for handling a whole Device representation - remove this comment later
        cursor.execute("SELECT 1 FROM devices WHERE mac_address = ?", (mac_address,))
        return cursor.fetchone() is not None

    @db_transaction
    def is_device_connected(self, cursor: Cursor, mac_address: str) -> bool:
        """ Checks if device is currently connected; False if device doesn't exist. """
        cursor.execute("SELECT currently_connected FROM devices WHERE mac_address = ?", (mac_address,))
        result = cursor.fetchone()
        return bool(result[0]) if result else False

    @db_transaction
    def get_device(self, cursor: Cursor, mac_address: str) -> Device | None:
        """ Gets device by MAC address. """
        cursor.execute("SELECT * FROM devices WHERE mac_address = ?", (mac_address,))
        result = cursor.fetchone()
        return self._row_to_device(result) if result else None

    @db_transaction
    def get_all_devices(self, cursor: Cursor) -> list[Device]:
        """ Gets all devices. """
        cursor.execute("SELECT * FROM devices")
        rows = cursor.fetchall()
        return [self._row_to_device(r) for r in rows]

    @db_transaction
    def get_new_devices(self, cursor: Cursor) -> list[Device]:
        """ Gets devices first seen in most recent scan. """
        scan_id = self.get_last_scan(cursor=cursor).scan_id
        cursor.execute()  # TODO: get devices by scan id
        # ?? or maybe use the scan timestamp and get devices first seen at that time
        rows = cursor.fetchall()
        return [self._row_to_device(r) for r in rows]

    @db_transaction
    def get_connected_devices(self, cursor: Cursor) -> list[Device]:
        """ Gets devices flagged as currently connected. """
        cursor.execute("SELECT * FROM devices WHERE currently_connected = 1")
        rows = cursor.fetchall()
        return [self._row_to_device(r) for r in rows]

    @db_transaction
    def get_disconnected_devices(self, cursor: Cursor) -> list[Device]:
        """ Gets devices flagged as currently disconnected. """
        cursor.execute("SELECT * FROM devices WHERE currently_connected = 0")
        rows = cursor.fetchall()
        return [self._row_to_device(r) for r in rows]

    @db_transaction
    def get_stale_devices(self, cursor: Cursor, days: int = 30) -> list[Device]:
        """ Gets devices not seen in N days; deemed stale. """
        cutoff = (datetime.now().astimezone() - timedelta(days=days)).isoformat()
        cursor.execute("SELECT * FROM devices WHERE last_seen < ?", (cutoff,))
        rows = cursor.fetchall()
        return [self._row_to_device(r) for r in rows]

    @db_transaction
    def get_devices_by_vendor(self, cursor: Cursor, vendor: str) -> list[Device]:
        """ Gets devices matching vendor. """
        cursor.execute("SELECT * FROM devices WHERE vendor = ?", (vendor,))
        rows = cursor.fetchall()
        return [self._row_to_device(r) for r in rows]

    # == Update Operations ==
    @db_transaction
    def update_device(self, cursor: Cursor, device: Device):
        """ Updates device row from provided Device object; preserves known values when new ones are unknown. """
        cursor.execute("""--sql
            UPDATE devices
            SET
                ip_address = COALESCE(?, ip_address),       -- COALESCE purely to avoid wiping IPs with null
                hostname = COALESCE(?, hostname),           -- not always known - keep old if null
                vendor = COALESCE(?, vendor),
                os = COALESCE(?, os),
                device_type = COALESCE(?, device_type),
                -- first_seen is immutable, NEVER update
                last_seen = ?,
                session_start = COALESCE(?, session_start), -- keep old value unless caller passes a new one
                currently_connected = ?
            WHERE mac_address = ?
        """, (
            device.ip_address, device.hostname, device.vendor, device.os,
            device.device_type, device.last_seen, device.session_start,
            device.currently_connected, device.mac_address
        ))

        if cursor.rowcount == 0:
            raise ValueError(f"No device with MAC {device.mac_address}")

    # !! DISCOVERY !! split off some device updating concerns to `enrich_device`
    # update_device - "the caller observed this device's presence." It always has last_seen, currently_connected, and (for a scan) ip_address.
    #                  The enrichment columns ride along via COALESCE if the scan happened to grab them.

    # enrich_device - "the caller learned metadata about a known device." It has only hostname/vendor/os/device_type.
    # It must NOT touch last_seen/session_start/currently_connected, because the fingerprint pass has no business asserting presence state.

    @db_transaction
    def enrich_device(self, cursor: Cursor, device: Device):
        ...

    @db_transaction
    def set_device_connected(self, cursor: Cursor, mac_address: str, new_value: bool):
        """ Sets the connected/disconnected flag on a single device. """
        cursor.execute("""--sql
            UPDATE devices
            SET currently_connected = ?
            WHERE mac_address = ?
        """, (new_value, mac_address))

        if cursor.rowcount == 0:
            raise ValueError(f"No device with MAC {mac_address}")
            # TODO: turn all of these statements into custom DeviceNotFoundError types

    # NOTE: no mark_devices_online needed
    # Batch offline-marking arises out of a need because scans often find many devices have
    # dropped at once; while online-marking happens per-device during scan processing.

    @db_transaction
    def mark_devices_disconnected(self, cursor: Cursor, mac_list: list[str]):
        """ Bulk updates connection status to disconnected for given devices. """
        # silent no-op on empty list, marks nothing
        if len(mac_list) == 0:
            return

        placeholders = self._qmark_placeholders(len(mac_list))
        cursor.execute(f"""--sql
            UPDATE devices
            SET currently_connected = 0
            WHERE mac_address IN ({placeholders})
        """, mac_list)

        if cursor.rowcount != len(mac_list):  # FIXME: confirm this works
            raise ValueError(f"At least one of the provided MACs do not correspond to an existing device: {mac_list}")

    # == Delete Operations ==
    @db_transaction
    def delete_device(self, cursor: Cursor, mac_address: str):
        """ Deletes device by MAC address. """
        if self.exists_device(mac_address, cursor=cursor):
            cursor.execute("DELETE FROM devices WHERE mac_address = ?", (mac_address,))


    # === Scans Table CRUD Operations ===

    # == Create Operations ==
    @db_transaction
    def create_scan(self, cursor: Cursor, scan_result: ScanResult) -> int:
        """ Inserts new scan record and returns scan id. """
        cursor.execute("""--sql
            INSERT INTO scans (timestamp, scan_duration_ms, device_count)
            VALUES (?, ?, ?) RETURNING scan_id
        """, (scan_result.timestamp, scan_result.scan_duration_ms, len(scan_result.sightings)))
        return cursor.fetchone()[0]  # fetch scan_id of newly created row

    @db_transaction
    def create_scan_with_sightings(self, cursor: Cursor, scan_result: ScanResult) -> int:
        """ Inserts new scan record with all its associated sightings. """
        scan_id = self.create_scan(scan_result, cursor=cursor)  # reuse cursor connection :P

        # Create sightings from new scan
        for sighting in scan_result.sightings:
            sighting.scan_id = scan_id
            self.create_sighting(sighting, cursor=cursor)

        return scan_id

    # == Read Operations ==
    @db_transaction
    def exists_scan(self, cursor: Cursor, scan_id: int) -> bool:
        """ Checks if scan exists by scan id. """
        cursor.execute("SELECT 1 FROM scans WHERE scan_id = ?", (scan_id,))
        return cursor.fetchone() is not None

    @db_transaction
    def get_scan(self, cursor: Cursor, scan_id: int) -> ScanResult | None:
        """ Gets scan by scan id. """
        cursor.execute("SELECT * FROM scans WHERE scan_id = ?", (scan_id,))
        result = cursor.fetchone()
        return self._row_to_scan(result) if result else None

    @db_transaction
    def get_last_scan(self, cursor: Cursor) -> ScanResult | None:
        """ Gets last scan (most recently inserted scan?). """
        # FIXME: how to implement this
        ...

    @db_transaction
    def get_scan_device_count(self, cursor: Cursor, scan_id: int) -> int | None:
        """ Gets device count of scan by scan id. """
        cursor.execute("SELECT device_count FROM scans WHERE scan_id = ?", (scan_id,))
        result = cursor.fetchone()
        return result[0] if result else None

    @db_transaction
    def get_scan_with_sightings(self, cursor: Cursor, scan_id: int) -> ScanResult | None:
        """ Gets scan by scan id, populated with all its associated sightings. """
        scan = self.get_scan(scan_id, cursor=cursor)
        if scan is None:
            return
        scan.sightings = self.get_sightings_for_scan(scan_id, cursor=cursor)
        return scan

    @db_transaction
    def get_all_scans(self, cursor: Cursor) -> list[ScanResult]:
        """ Gets all scans. """
        cursor.execute("SELECT * FROM scans")
        rows = cursor.fetchall()
        return [self._row_to_scan(r) for r in rows]

    # == Update Operations ==
    ...  # TODO: have not thought about how we approach the design of update_scan

    # == Delete Operations ==
    @db_transaction
    def delete_scan(self, cursor: Cursor, scan_id: int):
        """ Deletes scan by scan id. """
        if self.exists_scan(scan_id, cursor=cursor):
            cursor.execute("DELETE FROM scans WHERE scan_id = ?", (scan_id,))


    # === Sightings Table CRUD Operations ===

    # == Create Operations ==
    @db_transaction
    def create_sighting(self, cursor: Cursor, sighting: DeviceSighting):
        """ Inserts new device sighting record. """
        cursor.execute("""--sql
            INSERT INTO device_sightings (
                scan_id, mac_address, ip_address,
                hostname, os, timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            sighting.scan_id, sighting.mac_address, sighting.ip_address,
            sighting.hostname, sighting.os, sighting.timestamp
        ))

    # == Read Operations ==
    @db_transaction
    def exists_sighting(self, cursor: Cursor, scan_id: int, mac_address: str) -> bool:
        """ Checks if sighting exists by scan id and MAC address. """
        cursor.execute("""--sql
            SELECT 1 FROM device_sightings
            WHERE scan_id = ? AND mac_address = ?
        """, (scan_id, mac_address))
        return cursor.fetchone() is not None

    @db_transaction
    def get_sighting(self, cursor: Cursor, scan_id: int, mac_address: str) -> DeviceSighting | None:
        """ Gets sighting by scan id and MAC address. """
        cursor.execute("""--sql
            SELECT * FROM device_sightings
            WHERE scan_id = ? AND mac_address = ?
        """, (scan_id, mac_address))
        result = cursor.fetchone()
        return self._row_to_sighting(result) if result else None

    @db_transaction
    def get_all_sightings(self, cursor: Cursor) -> list[DeviceSighting]:
        """ Gets all sightings. """
        cursor.execute("SELECT * FROM device_sightings")
        rows = cursor.fetchall()
        return [self._row_to_sighting(r) for r in rows]

    @db_transaction
    def get_sightings_for_scan(self, cursor: Cursor, scan_id: int) -> list[DeviceSighting]:
        """ Gets all sightings for given scan. """
        cursor.execute("SELECT * FROM device_sightings WHERE scan_id = ?", (scan_id,))
        rows = cursor.fetchall()
        return [self._row_to_sighting(r) for r in rows]

    @db_transaction
    def get_sightings_for_device(self, cursor: Cursor, mac_address: str) -> list[DeviceSighting]:
        """ Gets all sightings of device across all scans. """
        cursor.execute("SELECT * FROM device_sightings WHERE mac_address = ?", (mac_address,))
        rows = cursor.fetchall()
        return [self._row_to_sighting(r) for r in rows]

    # == Update Operations ==
    # (Sightings are immutable - no updates)

    # == Delete Operations ==
    @db_transaction
    def delete_sighting(self, cursor: Cursor, scan_id: int, mac_address: str):
        """ Deletes sighting by scan id and MAC address. """
        if self.exists_sighting(scan_id, mac_address, cursor=cursor):
            cursor.execute("""--sql
                DELETE FROM device_sightings
                WHERE scan_id = ? AND mac_address = ?
            """, (scan_id, mac_address))

    @db_transaction
    def delete_sightings_for_scan(self, cursor: Cursor, scan_id: int):
        """ Delete all sightings for given scan (cascade cleanup). """
        ...


    # === Composite Operations (Multi-Table) ===
    # TODO: RENAME
    # FIXME: good idea to offload task to external function?
    @db_transaction
    def mark_disconnected_devices(self, cursor: Cursor, scanned_devices: list[Device]):
        """ Marks scan-absent devices as disconnected. """
        unscanned = self.get_unscanned_devices(devices_scanned=scanned_devices, cursor=cursor)
        unscanned_macs = [d.mac_address for d in unscanned]
        self.mark_devices_disconnected(unscanned_macs, cursor=cursor)

    @db_transaction
    def save_scan_with_sightings(self, cursor: Cursor, scan: ScanResult) -> int:  # ATOMIC
        """ Saves scan with its sightings, upserts the sighted devices, marks unscanned devices offline, returns scan id. """
        scan_id = self.create_scan(scan, cursor=cursor)
        # NOTE: passing cursor keeps the whole function in one transaction - atomic

        scanned_devices = []
        for sighting in scan.sightings:
            device_found = sighting.to_device()  # device purely in the context of the sighting
            scanned_devices.append(device_found)

            # Create sighting
            sighting.scan_id = scan_id
            self.create_sighting(sighting, cursor=cursor)

            # Create new device record if never seen before
            if not self.exists_device(sighting.mac_address, cursor=cursor):
                self.create_device(device_found, cursor=cursor)
            # Update existing
            else:
                # Start new session if device was previously offline
                prev_connected = self.is_device_connected(sighting.mac_address, cursor=cursor)
                device_found.session_start = sighting.timestamp if not prev_connected else None
                self.update_device(device_found, cursor=cursor)

        self.mark_disconnected_devices(scanned_devices, cursor=cursor)

        return scan_id

    # == Helpers ==
    @db_transaction
    def get_unscanned_devices(self, cursor: Cursor, devices_scanned: list[Device]) -> list[Device]:
        """ Gets known devices absent from the provided scan results. """
        all_devices = set(self.get_all_devices(cursor=cursor))
        devices_scanned = set(devices_scanned)
        return list(all_devices - devices_scanned)


    # === Analytics & Query Operations ===

    # == Statistics ==
    @db_transaction
    def get_device_count(self, cursor: Cursor) -> int:
        """ Gets total count of devices. """
        cursor.execute("SELECT COUNT(*) FROM devices")
        return cursor.fetchone()[0]

    @db_transaction
    def get_connected_device_count(self, cursor: Cursor) -> int:
        """ Gets total count of currently connected devices. """
        cursor.execute("""--sql
            SELECT COUNT(*) FROM devices
            WHERE currently_connected = 1
        """)
        return cursor.fetchone()[0]

    @db_transaction
    def get_scan_count(self, cursor: Cursor) -> int:
        """ Gets total count of scans. """
        cursor.execute("SELECT COUNT(*) FROM scans")
        return cursor.fetchone()[0]

    # == Time-Based Queries ==
    @db_transaction
    def get_new_devices_since(self, cursor: Cursor, timestamp: datetime) -> list[Device]:
        ...
        # Devices first seen after timestamp

    @db_transaction
    def get_devices_last_seen_before(self, cursor: Cursor, timestamp: datetime) -> list[Device]:
        ...
        # Devices not seen since timestamp (candidates for cleanup)

    # == Connection Events ==
    @db_transaction
    def get_connection_timeline(self, cursor: Cursor, mac: str) -> list[tuple[datetime, str]]:
        ...
        # * Returns list of (timestamp, event_type) where event_type is "connected" or "disconnected"
        # * Derived from sightings + device.currently_connected


if __name__ == "__main__":
    db = SQLiteStore()
