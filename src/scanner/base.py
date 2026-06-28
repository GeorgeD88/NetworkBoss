from abc import ABC, abstractmethod
from storage.models import ScanResult

""" Scanner component is solely the host-discovery component. """


class ScannerInterface(ABC):

    @abstractmethod
    def scan(self) -> ScanResult:
        """ Discover hosts currently on the ___(?) network (shd elaborate? e.g. from curr netiface).

        Returns a ScanResult containing one DeviceSighting per discovered host.
        Each sighting carries at minimum: mac_address, ip_address, timestamp.
        Optional fields (hostname, os) may be populated if the scan method provides them.
        """
        ...

        """
        - scan() takes no arguments — all configuration (interface, timeout, retry count) lives in the constructor.
          The controller calls self.scanner.scan() and never passes config.
        - Return type is always ScanResult, regardless of scan method.
        - The interface says nothing about ARP, nmap, or any specific tool. ***It promises host discovery results.***
        - A MockScanner for testing implements this same interface and returns canned data.
        """
