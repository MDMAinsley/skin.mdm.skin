"""Pure conservative home recommendation; no account, network or Kodi writes."""
import math
import re


def memory_mb(label):
    if not isinstance(label, str):
        return None
    match = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(MB|MiB|GB|GiB)?\s*", label, re.I)
    if not match:
        return None
    value = float(match[1]) * (1024 if (match[2] or "").lower() in ("gb", "gib") else 1)
    return value if math.isfinite(value) and value > 0 else None


def recommend(memory, free_bytes, light=False):
    known_storage = type(free_bytes) in (int, float) and math.isfinite(free_bytes) and free_bytes >= 0
    if light:
        return False, "Flix has the Light artwork preference"
    if memory is None or not known_storage:
        return False, "Memory or available storage is unknown"
    if memory <= 2048:
        return False, "Total memory is 2 GiB or less"
    if free_bytes <= 512 * 1024 * 1024:
        return False, "Available userdata storage is 512 MiB or less"
    return True, "Memory and available storage support the artwork recommendation"


TESTED_FIRE_TV = {'AFTKRT', 'AFTMM'}

def full_recommendation(memory, free_bytes, hardware, light=False):
    if light or memory is None or type(free_bytes) not in (int, float) or free_bytes <= 512 * 1024 * 1024:
        return False, 'Light artwork is selected, or memory/storage headroom is unavailable'
    cores, mhz = hardware.get('cores', 0), hardware.get('mhz')
    if mhz is None:mhz = {'AFTKRT':2000, 'AFTMM':1690}.get(hardware.get('model'))
    fast = cores >= 4 and ((mhz is not None and mhz >= 1600) or (mhz is None and not hardware.get('android')))
    if hardware.get('model') in TESTED_FIRE_TV and memory >= 1400 and fast:
        return True, 'Tested Fire TV model with four capable CPU cores'
    # A marketed 4 GB device reports less after firmware/hardware reservations.
    if str(hardware.get('model','')).startswith('AFT') and memory >= 1500 and fast:
        return True, '2 GB class Fire TV with CPU capability at least matching the tested sticks'
    if memory >= 3500 and fast:
        return True, '4 GB class memory or more with a capable four-core CPU'
    return False, 'Use a lighter automatic profile; Full remains available manually'
