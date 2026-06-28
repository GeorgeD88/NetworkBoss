from datetime import datetime, timedelta

def datetime_iso(dt: datetime = None, delta: timedelta = None) -> str:
    """ Converts datetime to ISO 8601 string with timezone offset.
        Defaults to current time; optional delta shift. """
    dt = dt or datetime.now()
    if delta is not None:
        # caller passes negative timedelta if subtracting
        dt = dt + delta
    return dt.astimezone().isoformat()

def parse_iso(iso: str) -> datetime:
    """ Converts ISO 8601 string with timezone offset to datetime """
    ...

# TODO: def convert from iso_timezone to current timezone