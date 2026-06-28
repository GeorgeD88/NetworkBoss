# Composite that chains multiple profilers, also implements ProfilerInterface itself.

from profiler.base import ProfilerInterface
from storage.models import Device


class ProfilerPipeline(ProfilerInterface):
    """ Runs multiple profilers in sequence, each enriching the device further.
        (controller doesn't know or care whether it's talking to a single profiler or pipeline of many) """

    def __init__(self, profilers: list[ProfilerInterface]):
        if not profilers:
            raise ValueError("Pipeline needs at least one profiler")
        self.profilers = profilers

    def profile(self, device: Device) -> Device:
        # order matters: one profiler might help another, e.g. vendor lookup before OS fingerprinting
        for profiler in self.profilers:
            device = profiler.profile(device)
        return device
