"""Apply the optional W4P2 controls to SV render resources."""
import os
import re
from pathlib import PurePosixPath


def changes(files, clod=False):
    lod = os.environ.get('W4T_CLIFF_LOD') == 'pin'
    fade = os.environ.get('W4T_CLIFF_FADE') == 'min'
    shadow = os.environ.get('W4T_CLOD_SHADOW') == 'off'
    out = {}
    if lod or fade or shadow:
        from W4P2_fixes import patch_files
        for path, body in files.items():
            if not path.endswith(('.trmdl', '.trmtr')):
                continue
            kinds = set()
            if lod:
                kinds.add('lod')
            if fade:
                kinds.add('fade')
            folder = PurePosixPath(path).parent.name
            if shadow and (clod or 'clod' in path.lower() or re.fullmatch(r'p1_\w+_cl[0-9a-f]{3}', folder)):
                kinds.add('shadow')
            patched, _ = patch_files({path: body}, kinds)
            out.update(patched)
    return out
