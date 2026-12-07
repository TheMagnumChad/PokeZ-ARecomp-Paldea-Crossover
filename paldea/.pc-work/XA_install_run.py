"""XA: run an XA navmesh builder inside a player install (W21/XW step), with its SV/Z-A member cache in the workspace.

UI_navmesh caches every game member it reads under D:/Games/Paldea/temp/ui/cache keyed by path only, which is this
PC's fixture, not the player's copy. Here the cache moves to {W21_PRIVATE_ROOT}/xa/<ws>cache (one per SV copy: the
caller passes --ws exactly as the install expands {ws}), then the named builder runs with the remaining argv.
SV members are read through W4_area_import.resolve, which follows the install's AY_CONFIG (the player's own SV copy).
  XA_install_run.py --ws {ws} <XA_script.py> <its args...>
"""
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True


def main(argv):
    if argv[:1] != ['--ws'] or len(argv) < 3:
        raise SystemExit(__doc__)
    ws, script, rest = argv[1], argv[2], argv[3:]
    root = Path(os.environ.get('W21_PRIVATE_ROOT', 'D:/Games/Paldea/pc-agent-20261114/private'))
    import UI_navmesh as U
    U.TEMP = root / 'xa' / f'{ws}cache'                # cached() writes TEMP/'cache'/<member>
    U.TEMP.mkdir(parents=True, exist_ok=True)
    sys.argv = [str(HERE / script), *rest]
    runpy.run_path(str(HERE / script), run_name='__main__')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
