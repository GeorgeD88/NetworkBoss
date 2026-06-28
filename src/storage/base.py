"""
Database interface - the contract every storage backend satisfies.

Lean summary of all public operations. SQLiteStore is the current implementation;
future backends (in-memory store for tests, etc.) implement this same interface.

Note: the `cursor` parameter visible inside SQLiteStore is an implementation detail
of how that backend achieves atomic composition. It does not appear in this contract -
public callers never pass a cursor.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from storage.models import Device, ScanResult, DeviceSighting


class DatabaseInterface(ABC):

    # === Devices ===
    @abstractmethod
    def create_device(self, device: Device) -> None: ...

    @abstractmethod
    def exists_device(self, mac_address: str) -> bool: ...

    @abstractmethod
    def is_device_connected(self, mac_address: str) -> bool: ...

    @abstractmethod
    def get_device(self, mac_address: str) -> Device | None: ...

    @abstractmethod
    def get_all_devices(self) -> list[Device]: ...

    @abstractmethod
    def get_new_devices(self) -> list[Device]: ...

    @abstractmethod
    def get_connected_devices(self) -> list[Device]: ...

    @abstractmethod
    def get_disconnected_devices(self) -> list[Device]: ...

    @abstractmethod
    def get_stale_devices(self, days: int = 30) -> list[Device]: ...

    @abstractmethod
    def get_devices_by_vendor(self, vendor: str) -> list[Device]: ...

    @abstractmethod
    def update_device(self, device: Device) -> None: ...

    @abstractmethod
    def enrich_device(self, device: Device) -> None: ...

    @abstractmethod
    def set_device_connected(self, mac_address: str, new_value: bool) -> None: ...

    @abstractmethod
    def mark_devices_disconnected(self, mac_list: list[str]) -> None: ...

    @abstractmethod
    def delete_device(self, mac_address: str) -> None: ...

    # === Scans ===
    @abstractmethod
    def create_scan(self, scan_result: ScanResult) -> int: ...

    @abstractmethod
    def create_scan_with_sightings(self, scan_result: ScanResult) -> int: ...

    @abstractmethod
    def exists_scan(self, scan_id: int) -> bool: ...

    @abstractmethod
    def get_scan(self, scan_id: int) -> ScanResult | None: ...

    @abstractmethod
    def get_last_scan(self) -> ScanResult | None: ...

    @abstractmethod
    def get_scan_device_count(self, scan_id: int) -> int | None: ...

    @abstractmethod
    def get_scan_with_sightings(self, scan_id: int) -> ScanResult | None: ...

    @abstractmethod
    def get_all_scans(self) -> list[ScanResult]: ...

    @abstractmethod
    def delete_scan(self, scan_id: int) -> None: ...

    # === Sightings ===
    @abstractmethod
    def create_sighting(self, sighting: DeviceSighting) -> None: ...

    @abstractmethod
    def exists_sighting(self, scan_id: int, mac_address: str) -> bool: ...

    @abstractmethod
    def get_sighting(self, scan_id: int, mac_address: str) -> DeviceSighting | None: ...

    @abstractmethod
    def get_all_sightings(self) -> list[DeviceSighting]: ...

    @abstractmethod
    def get_sightings_for_scan(self, scan_id: int) -> list[DeviceSighting]: ...

    @abstractmethod
    def get_sightings_for_device(self, mac_address: str) -> list[DeviceSighting]: ...

    @abstractmethod
    def delete_sighting(self, scan_id: int, mac_address: str) -> None: ...

    @abstractmethod
    def delete_sightings_for_scan(self, scan_id: int) -> None: ...

    # === Composite ===
    @abstractmethod
    def mark_disconnected_devices(self, scanned_devices: list[Device]): ...

    @abstractmethod
    def save_scan_with_sightings(self, scan: ScanResult) -> int: ...

    @abstractmethod
    def get_unscanned_devices(self, devices_scanned: list[Device]) -> list[Device]: ...

    # === Analytics ===
    @abstractmethod
    def get_device_count(self) -> int: ...

    @abstractmethod
    def get_connected_device_count(self) -> int: ...

    @abstractmethod
    def get_scan_count(self) -> int: ...

    @abstractmethod
    def get_new_devices_since(self, timestamp: datetime) -> list[Device]: ...

    @abstractmethod
    def get_devices_last_seen_before(self, timestamp: datetime) -> list[Device]: ...

    @abstractmethod
    def get_connection_timeline(self, mac: str) -> list[tuple[datetime, str]]: ...
