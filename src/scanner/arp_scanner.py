from scapy.all import ARP, Ether, srp
from storage.models import DeviceSighting, ScanResult
from scanner.base import ScannerInterface
from scanner.helpers import get_default_gateway_ipv4, get_ipv4_for_interface
from utils import datetime_iso
import ipaddress
import time


class ARPScanner(ScannerInterface):

    def __init__(self, interface_name: str = None, timeout: int = 2, retry: int = 1):
        if interface_name is None:
            interface_name = get_default_gateway_ipv4()[1]
        self.interface = interface_name
        self.timeout = timeout
        self.retry = retry

    def scan(self) -> ScanResult:
        # Get IPv4 address info of the interface
        self.if_addresses = get_ipv4_for_interface(self.interface)

        # Extract IP address and netmask
        my_ip = self.if_addresses['addr']
        netmask = self.if_addresses['netmask']

        # Calculate network range to scan
        network = ipaddress.IPv4Network(f'{my_ip}/{netmask}', strict=False)

        # Build ARP request packet
        arp_request     = ARP(pdst=str(network))          # target: entire subnet
        broadcast_frame = Ether(dst="ff:ff:ff:ff:ff:ff")  # destination: broadcast MAC
        packet          = broadcast_frame / arp_request   # Layer 2 frame + ARP payload

        # Broadcast ARP requests across the subnet and collect replies
        scan_timestamp = datetime_iso()
        start = time.monotonic()
        print(f'Scanning {network} on interface {self.interface}...')
        answered, _ = srp(
            packet,
            timeout=2,      # Wait 2 seconds for responses (matches arp-scan)
            retry=1,        # Resend unresponded packets once
            inter=0,        # No delay between packets
            verbose=False
        )
        duration_ms = (time.monotonic() - start) * 1000

        # Return discovered devices
        print(f'Found {len(answered)} devices:')  # later usurp prints into logging
        scan = ScanResult(scan_timestamp, duration_ms)
        for _, received in answered:
            scan.sightings.append(DeviceSighting(
                mac_address=received.hwsrc,
                ip_address=received.psrc,
                timestamp=scan.timestamp  # FIXME: can we get exact sighting timestamp as we receive replies?
            ))

        return scan

if __name__ == "__main__":
    scanner = ARPScanner()
    scan = scanner.scan()  # answered replies
    # == CONFIRMING OUTPUT == TODO:  write proper test in `test_scanners.py`
    for sighting in scan.sightings:
        print(sighting)
