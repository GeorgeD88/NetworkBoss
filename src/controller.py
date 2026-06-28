# run with: sudo ../.venv/bin/python controller.py  # -- run in src/ for *.db file location

from scanner.arp_scanner import ARPScanner
from profiler.mac_vendor import MACVendorProfiler
from storage.models import Device, DeviceSighting, ScanResult
from storage.database import SQLiteStore
from display import display_devices
# from helpers import get_default_gateway, get_interface_addresses
from time import sleep

SCAN_FREQ = 10#60  # in seconds


# == Initialization of Components ==
db = SQLiteStore()
scanner = ARPScanner()
# scanner = ARPScanner(interface=..., timeout=...)  # <- TODO:
profiler = MACVendorProfiler()


# == Device Loop ==
while True:
    # 1. Scan the network
    scan_result = scanner.scan()  # Returns ScanResult with sightings

    # 2. Process what we found
    # 3. Mark absent devices as offline
    # 4. Save the scan itself
    db.save_scan_with_sightings(scan_result)

    # FIXME: should we do `mark_devices_disconnected` here instead, rather than put so much into one function?
    # because then detecting new devices is a similar level task, but it needs to be separate

    # 5. Detect new devices
    # Question: Which devices in this scan are new (first time seen)?
    # → DATABASE OPERATION NEEDED or LOGIC?
    # new_devices = db.get_new_devices()

    # 6. Display dashboard & Alert about new devices
    # print(f"New device: {mac}")
    # vendor_lookup.main(scan_result)
    print('\n'*50)
    devices = db.get_all_devices()
    display_devices(devices)

    print()
    sleep(SCAN_FREQ)
    print()
