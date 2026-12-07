"""Run one HL control: HD_run's pinned ET/PG production mount, then the HL olive layer (HL_olive.mount)."""
from pathlib import Path
import sys

import HD_run
import HL_olive
import W25M_run as host

_mount_like_ey = host.mount_like_ey


def mount_like_ey():
    pg = _mount_like_ey()
    lower = pg.W25_run.mount

    def mount(value, data):
        report = lower(value, data)
        return dict(report, hl=HL_olive.mount(data))
    pg.W25_run.mount = mount
    return pg


host.mount_like_ey = mount_like_ey

if __name__ == '__main__':
    sys.exit(HD_run.run(Path(sys.argv[-1])))
