"""Mount one GK field encounter in the runner's fresh private QA copy."""
from pathlib import Path
import os
import sys

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
GK = PRIVATE / 'GK'


def mount(value, data):
    if value not in (998, 999):
        raise ValueError(value)
    dest = Path(data) / 'mods/gk/romfs'
    dest.mkdir(parents=True, exist_ok=False)
    ge = PRIVATE / 'GE/w12/romfs'
    sources = [ge, GK/'w12-gk-01/romfs', GK/'w16-gk-01/mods/w16-overworld-behavior/romfs',
               GK/f'spawn-{value}/romfs']
    count = 0
    for source in sources:
        if not source.is_dir():
            raise FileNotFoundError(source)
        for folder, dirs, files in os.walk(source):
            if source == ge and Path(folder) == ge/'ik_pokemon':
                dirs.remove('data')
            for name in files:
                path = Path(folder)/name
                target = dest/path.relative_to(source)
                if len(str(target)) >= 260:
                    raise ValueError(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                os.link(path, target)
                count += 1
    return dict(mode='gk', value=value, files=count)


if __name__ == '__main__':
    import run_unified_za_qa as qa
    qa.LAYERS['gk_species'] = 'GK_run'
    raise SystemExit(qa.main(sys.argv[1]))
