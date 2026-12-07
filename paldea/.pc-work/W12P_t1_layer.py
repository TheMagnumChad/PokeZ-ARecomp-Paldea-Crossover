"""W12P t1 layer: the W6C t1 stack (W6C_t1_layer: W12 + W16 + W6C stage + t1 travel tables), then the sealed W12P
revision (stock-shaped packs + merged directory for W12 species), mounted last.

value = W6C_t1_layer's value + {'w12p': '<revision>'}. After mounting, no other mounted mod may layer a packed member
with different bytes (W12P_pack.qa_overrides). The packs only take effect on a host with the W12P merge
(W12P_fs_packs.c); W12P_t1_run refuses to start otherwise."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12P_pack as P  # noqa: E402
import W6C_t1_layer as T1  # noqa: E402


def _revision(value):
    rev = value.get('w12p')
    if not isinstance(rev, str) or not rev.startswith('w12p-'):
        raise ValueError(f'w12p revision expected, got {rev!r}')
    return rev


def mount(value, data):
    rev = _revision(value)
    base = T1.mount({k: v for k, v in value.items() if k != 'w12p'}, data)
    w12p = P.mount(data, rev)
    # W12_mount copies only the manifest's files; the host lists a mod as a layer only when it has a romfs folder
    # (mod_layout.c find_leaf), and w12p_packs_install looks for <layer>/../w12p. The folder stays empty.
    (Path(data) / 'mods' / rev / 'romfs').mkdir(exist_ok=False)
    bad = P.qa_overrides(data=data, r=P.json.loads((P.mods_root() / rev / P.PAYLOAD / 'w12p.json').read_text('utf-8')))
    if bad:
        raise ValueError(f'W12P: mounted layers change packed members: {bad[:3]}')
    return {**base, 'w12p': rev, 'w12p_mount': w12p}


def dry_check(value):
    rev = _revision(value)
    out = T1.dry_check({k: v for k, v in value.items() if k != 'w12p'})
    bad = P.check(rev)
    if bad:
        raise ValueError(f'W12P check failed: {bad[:3]}')
    return {**out, 'w12p': rev, 'w12p_check': 'ok'}
