from helpers import populate_db_devices, filler_macs

# Remember *AAA*!!! Arrange -> Act -> Assert


def test_populate_db_devices(db):
    macs = filler_macs(5)  # -- Arrange
    populate_db_devices(existing_db=db, macs=macs)  # -- Act

    # -- Assert that the supposedly created devices' MACs exist in the db
    for mac in macs:
        assert db.exists_device(mac) is True
        device = db.get_device(mac)  # asserting `get_device` does not raise
        assert device.mac_address == mac
