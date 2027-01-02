"""Shared D-096 pump row datums in metres."""
PUMP_X = -16.50
PUMP_PITCH = 6.3702


def circulation_source():
    """Read only the calculation inputs. Gas-service layout needs just the row datums."""
    import os
    from pathlib import Path
    import sys
    hub = Path(os.environ.get('FAST_SALT_HUB', Path(__file__).resolve().parents[2]/'fastSalt'))
    package = str(hub.resolve()/'design/engineering')
    if package not in sys.path:
        sys.path.insert(0, package)
    from fast_salt_engineering import circulation
    return circulation
