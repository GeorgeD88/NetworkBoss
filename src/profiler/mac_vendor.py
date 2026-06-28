from profiler.base import ProfilerInterface
from storage.models import Device
from mac_vendor_lookup import MacLookup, VendorNotFoundError


class MACVendorProfiler(ProfilerInterface):

    def __init__(self):
        self.lookup = MacLookup()

    def profile(self, device: Device) -> Device:
        if device.vendor is not None:  # don't overwrite existing vendor
            return device

        try:
            device.vendor = self.lookup.lookup(device.mac_address)
        except VendorNotFoundError:
            pass

        return device
