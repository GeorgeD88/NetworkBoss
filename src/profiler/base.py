from abc import ABC, abstractmethod
from storage.models import Device


class ProfilerInterface(ABC):

    @abstractmethod
    def profile(self, device: Device) -> Device: ...
    # FIXME, aka: profile_device(..)
    """ Add identifying metadata to a device.

    Fills in fields it knows about (vendor, os, hostname, device_type),
    leaves fields it doesn't know about untouched.
    Returns the same Device object (mutated). Caller should persist changes.
    """