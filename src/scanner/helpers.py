import netifaces


def get_default_gateway_ipv4() -> tuple[str, str]:
    """ Returns the gateway IP and interface name for the default IPv4 route. """
    gateways = netifaces.gateways()
    return gateways['default'][netifaces.AF_INET]

def get_ipv4_for_interface(interface: str) -> str:
    """ Returns the IPv4 address info for the given interface. """
    addresses = netifaces.ifaddresses(interface)
    return addresses[netifaces.AF_INET][0]
