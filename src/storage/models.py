from dataclasses import dataclass, field
from typing import Optional, List

ISOtimestamp = str  # ISO 8601 format with timezone, e.g. "2026-05-17T14:30:00+00:00"


@dataclass
class Device:
    # Core identityq
    mac_address: str
    ip_address: Optional[str] = None

    # Profiling (enrichment layer)
    hostname: Optional[str] = None
    vendor: Optional[str] = None
    os: Optional[str] = None
    device_type: Optional[str] = None  # phone/laptop/TV

    # Session tracking (controller)
    first_seen: Optional[ISOtimestamp] = None
    last_seen: Optional[ISOtimestamp] = None
    session_start: Optional[ISOtimestamp] = None
    currently_connected: bool = False  # offline until proven online

    def __hash__(self):
        return hash(self.mac_address)  # hash by MAC only

    def __eq__(self, other):
        if not isinstance(other, Device):  # non-devices are instantly not equal
            return False
        return self.mac_address == other.mac_address  # compare by MAC only

@dataclass
class DeviceSighting:
    mac_address: str
    ip_address: str  # must exist to appear in scans

    # Optional fingerprinting (if scan provided it, e.g. nmap)
    hostname: Optional[str] = None
    os: Optional[str] = None
    # later: open ports, active services, etc.

    # Both come from the scan
    timestamp: Optional[ISOtimestamp] = None
    scan_id: Optional[int] = None  # filled after DB insert

    def __str__(self) -> str:  # !! TEMP, del later or deliberately design good __str__ methods for all dataclasses
        string = f"DeviceSighting({self.mac_address}, {self.ip_address}"
        string += ", " + (self.hostname if self.hostname else "(Unknown)")
        # if self.hostname:
        #     string += ", " + self.hostname
        if self.os:
            string += ", " + self.os
        string += f", {self.timestamp})"
        return string
        # return f"DeviceSighting({self.mac_address}, {self.ip_address}, {self.timestamp})"

    def to_device(self) -> Device:
        """ Builds Device from this sighting's perspective; temporal fields reflect strictly this observation. """
        return Device(
            mac_address=self.mac_address,
            ip_address=self.ip_address,
            hostname=self.hostname,
            os=self.os,
            first_seen=self.timestamp,
            last_seen=self.timestamp,
            session_start=self.timestamp,
            currently_connected=True
        )

@dataclass
class ScanResult:  # output from any scanner
    timestamp: ISOtimestamp  # start time of scan
    scan_duration_ms: Optional[int] = None
    sightings: List[DeviceSighting] = field(default_factory=list)
    scan_id: Optional[int] = None  # filled after DB insert

@dataclass
class DeviceProfile:  # NOTE: prematurely defining it to not forget it
    mac_address: str
    hostname: Optional[str] = None
    vendor: Optional[str] = None
    os: Optional[str] = None
    device_type: Optional[str] = None  # phone/laptop/TV
    ...

@dataclass
class Alert:
    pass