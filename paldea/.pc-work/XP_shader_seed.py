"""XP: shader warm start for QA (and the evidence for the player route). Pokémon Z-A's shader preparation
(runtime/nvn/shader_prep.c) builds the shipped 4,404 variants before play only if the data folder holds
cache/shader_code_game.bin: the start screen makes it (launcher.mm shader_code_kick -> zaprompts --shader-code), but QA
boots and the crossover player route (tools/crossover.py: LARECOMP_NO_LAUNCHER=1, --play) never show the start screen,
and QA data folders are per run (VP_shared.cleanup removes data/cache) - so every run compiles everything at first use.
  make            seed folder D:/Games/Paldea/temp/xp-shader-seed/: cache/shader_code_game.bin (+ .made) for the stock
                  list + paldea_variants.txt (XP_seen_merge.py), and paldea_list.txt = stock list + Paldea variants
                  (for LARECOMP_SHADER_LIST). Runs tools/za/prompt_textures.py --shader-code (reads the game image).
  seed(data_dir)  (runner hook) copy the seed's cache/ into <run>/data/cache before launch; returns the env to add.
  keep(data_dir, label)  (cleanup hook) save <run>/data/cache/shader_seen.txt before data/cache is removed.
Never shipped: the code file is made from the user's own game files and stays on D:.
Usage: XP_shader_seed.py make [--romfs PATH] | --check"""
import os, shutil, subprocess, sys

HOST = 'D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover'
SEED = 'D:/Games/Paldea/temp/xp-shader-seed/'
ROMFS = 'D:/Games/Paldea/pc-agent-20261114/private/world-integration-inputs-01/za/romfs.bin'
OOZ = r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Lumiose Online ZA Recomp\release-v127\ZA Recomp\zaprompts\_internal\ooz.dll'
PY = r'C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
STOCK = HOST + '/runtime/nvn/shader_variants_za.txt'


def hashes(path):
    out = set()
    for line in open(path, encoding='utf-8', errors='replace'):
        if line[:1] not in 'GC':
            continue
        for tok in line.split():
            if tok[:3] in ('vs=', 'fs=', 'cs=') and len(tok) >= 4:
                h = int(tok[3:19], 16)
                if h: out.add(h)
    return out


def make(romfs):
    os.makedirs(SEED + 'cache', exist_ok=True)
    pal = SEED + 'paldea_variants.txt'
    need = hashes(STOCK) | (hashes(pal) if os.path.exists(pal) else set())
    st = os.stat(romfs)
    with open(SEED + 'cache/shader_code_game.bin.need', 'w', newline='\n') as f:  # (launcher.mm's form: identity, hashes)
        f.write('# %x %x\n' % (st.st_size, int(st.st_mtime)))
        f.writelines('%016x\n' % h for h in sorted(need))
    with open(SEED + 'paldea_list.txt', 'w', encoding='utf-8', newline='\n') as f:
        f.write(open(STOCK, encoding='utf-8').read().rstrip('\n') + '\n')
        if os.path.exists(pal): f.write(open(pal, encoding='utf-8').read())
    r = subprocess.run([PY, HOST + '/tools/za/prompt_textures.py', '--ooz', OOZ, '--romfs', romfs,
                        '--shader-code', SEED + 'cache/shader_code_game.bin',
                        '--shader-need', SEED + 'cache/shader_code_game.bin.need'],
                       cwd=SEED, capture_output=True, text=True, timeout=3600)
    print((r.stdout + r.stderr).strip()[-400:])
    return r.returncode


def seed(data_dir):
    """Runner hook: <run>/data/cache gets the seed before launch. Returns env additions."""
    src = SEED + 'cache'
    if not os.path.isfile(src + '/shader_code_game.bin'):
        return {}
    shutil.copytree(src, os.path.join(data_dir, 'cache'), dirs_exist_ok=True)
    return {'LARECOMP_SHADER_LIST': SEED + 'paldea_list.txt'} if os.path.isfile(SEED + 'paldea_list.txt') else {}


def keep(data_dir, label):
    """Cleanup hook (before VP_shared.cleanup removes data/cache): keep the run's seen list for the Paldea list."""
    p = os.path.join(data_dir, 'cache', 'shader_seen.txt')
    if os.path.isfile(p):
        os.makedirs(SEED + 'seen', exist_ok=True)
        shutil.copyfile(p, SEED + 'seen/' + label + '.txt')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['make']:
        sys.exit(make(a[2] if a[1:2] == ['--romfs'] else ROMFS))
    st = hashes(STOCK)
    assert len(st) > 1000 and os.path.isfile(OOZ) and os.path.isfile(ROMFS), (len(st), OOZ, ROMFS)
    print('check ok: stock list', len(st), 'shader hashes; ooz and romfs present; seed', SEED,
          'ready' if os.path.isfile(SEED + 'cache/shader_code_game.bin') else 'not made yet')
