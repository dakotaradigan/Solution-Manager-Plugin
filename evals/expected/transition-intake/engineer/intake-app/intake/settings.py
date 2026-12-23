"""Feature switches. Each one is off until an engineer turns it on."""

import os


class FeatureOff(RuntimeError):
    pass


def require_smart_intake():
    """SMART_INTAKE=on turns on submit_request and upload_file. Off by default."""
    if os.environ.get("SMART_INTAKE", "off").lower() != "on":
        raise FeatureOff("Set SMART_INTAKE=on to use the smart intake form.")
