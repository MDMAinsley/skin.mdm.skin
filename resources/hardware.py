"""Read a small device report once; never benchmark or change device settings."""
import os
from pathlib import Path
import subprocess


def facts(android=False):
    model = ''
    if android:
        try:
            model = subprocess.check_output(['/system/bin/getprop', 'ro.product.model'],
                                            text=True, timeout=1).strip()
        except (OSError, subprocess.SubprocessError, UnicodeError):
            pass
    speeds = []
    for path in list(Path('/sys/devices/system/cpu').glob('cpu[0-9]*/cpufreq/cpuinfo_max_freq'))[:64]:
        try:
            value = int(path.read_text().strip()) / 1000
            if 100 <= value <= 10000:
                speeds.append(value)
        except (OSError, ValueError):
            pass
    return dict(model=model, cores=os.cpu_count() or 0, mhz=max(speeds, default=None), android=android)
