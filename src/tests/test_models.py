"""
Tests for data models component (models.py dataclasses),
Remember AAA!!! Arrange -> Act -> Assert
"""
from helpers import make_device


def test_device_set_difference():
    # -- Arrange
    a = make_device(mac="AA:BB:CC:DD:EE:01")
    b = make_device(mac="AA:BB:CC:DD:EE:02")
    c = make_device(mac="AA:BB:CC:DD:EE:03")
    d = make_device(mac="AA:BB:CC:DD:EE:04")
    e = make_device(mac="AA:BB:CC:DD:EE:05")
    all_devices = {a, b, c, d, e}
    scanned = {a, c, d}  # remains: b, e

    # -- Act
    unscanned = all_devices - scanned

    # -- Assert
    assert len(unscanned) == 2
    assert unscanned == {b, e}
