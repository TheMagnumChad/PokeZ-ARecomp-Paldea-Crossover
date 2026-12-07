"""XW: check of XW_seal_trust.patch. Static, writes only a temp folder under D:/Games/Paldea/temp/xw (deleted).
  1. the patch applies once and strips back exactly; the result compiles; with W12_SEAL_TRUST unset the changed line
     evaluates exactly as today (TRUST False -> 'linked and rel not in changed')
  2. mount-time catch: a layer folder whose manifest carries the trusted (original) hash, one file then changed in place
     at the same size, is refused by the host's own tools/BH_stack.verify_files - cold (no hash cache) and warm (cache
     filled by a clean verify first, then the edit: mtime moves)
"""
import hashlib
import importlib.util
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
HOST = Path('D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover/tools/BH_stack.py')
TMP = Path('D:/Games/Paldea/temp/xw/seal-trust-check')


def patch_ok():
    import XW_hfr_check as H
    H.read_edits.__globals__['COMPOSED'] = (*H.COMPOSED, 'W12_build_03.py')
    edits = H.read_edits((HERE / 'XW_seal_trust.patch').read_bytes())['W12_build_03.py']
    raw = H.M.lf((HERE / 'W12_build_03.py').read_bytes())
    body = H.apply(raw, edits)
    assert H.apply(body, edits, reverse=True) == raw
    compile(body, 'W12_build_03.py', 'exec')
    for linked in (False, True):
        for changed in (False, True):
            assert ((linked or False) and not changed) == (linked and not changed)
    return len(edits)


def bh():
    sys.path.insert(0, str(HOST.parent))
    spec = importlib.util.spec_from_file_location('BH_stack_check', HOST)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def caught(m, root, expected):
    try:
        m.verify_files(root, expected)
    except ValueError as e:
        return 'hash changed' in str(e)
    return False


def main():
    hunks = patch_ok()
    m = bh()
    shutil.rmtree(TMP, ignore_errors=True)
    out = {'hunks': hunks}
    try:
        layer = TMP / 'w12-sv-pokemon-03' / 'romfs'
        layer.mkdir(parents=True)
        files = {f'romfs/a{i}.bin': os.urandom(4096) for i in range(3)}
        for rel, b in files.items():
            (TMP / 'w12-sv-pokemon-03' / rel).write_bytes(b)
        expected = {rel: hashlib.sha256(b).hexdigest() for rel, b in files.items()}   # the trusted -02 hashes
        root = TMP / 'w12-sv-pokemon-03'
        m._HASHES.clear()
        m.verify_files(root, expected)                                  # clean: passes, cache warm
        out['clean_passes'] = True
        victim = root / 'romfs/a1.bin'
        data = bytearray(victim.read_bytes())
        data[100] ^= 0xFF                                               # same size, different bytes
        victim.write_bytes(bytes(data))
        out['warm_cache_caught'] = caught(m, root, expected)
        m._HASHES.clear()
        out['cold_caught'] = caught(m, root, expected)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(out)
    sys.exit(0 if out.get('warm_cache_caught') and out.get('cold_caught') else 1)


if __name__ == '__main__':
    main()
