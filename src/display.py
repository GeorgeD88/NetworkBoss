# basic console printer for MVP, terminal UI later

""" no interface needed until we have two implementations (console vs terminal UI)
    then it graduates to display/ folder with a base and two implementations, same pattern as the others. """
from storage.models import Device

def display_devices(devices: list[Device]):  # TODO: -stub
    pass # TODO: console table output

    # print('MAC\t\t\tIP\t\tconnected?\tlast seen\t\t\t\tsesh start\t\t\t\tfirst seen')
    # for d in devices:
    #     print(f'{d.mac_address}\t{d.ip_address}\t{d.currently_connected}\t\t{d.last_seen}\t{d.session_start}\t{d.first_seen}')
        # TODO: parse ISO time string into something human readable
        # TODO: add big alert next to devices that (1) just newly joined, (2) just went online, or (3) just went offline
