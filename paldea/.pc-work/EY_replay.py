"""Run ET's held two-leg control with W16 after its sealed W12 forms."""
import runpy
from pathlib import Path
import DI_form_slots
import W16_mount

mount_forms = DI_form_slots.mount


def mount_with_behavior(data, *args, **kwargs):
    report = mount_forms(data, *args, **kwargs)
    W16_mount.mount(data)
    return report


if __name__ == '__main__':
    DI_form_slots.mount = mount_with_behavior
    runpy.run_path(str(Path(__file__).with_name('ET_replay.py')), run_name='__main__')
