"""Verify a private, lossless decode of the original Academy arch HDR lightmap."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from verify_violet_academy_walk_runtime import completed_run
from za_academy_arch_hdr import RGBA_BYTES, SOURCE_BYTES, SOURCE_SHA, attenuate, linear_blocks
from za_academy_arch_emission import BASE_FRAMES, RUN
from za_native_scene_delivery import QA
from za_native_station_profile_diff import bounded_bytes
from za_paldea_world_qa import sealed_receipt


PRIVATE = QA.parent / 'academy-arch-hdr-01'
SOURCE = QA / RUN / 'data/mods/violet-station-assets/romfs/field/model/p1/acad/a_sch_entrance01_lmg01_lgt.bntx'
EMISSION_RECEIPT = '6ed1d8b5a5b2c881019e99461376f542bd58d61cb577c4642e8e034b8b247e40'
REPO = Path(r'D:\Games\Paldea\PokeZ-ARecomp-Paldea-Crossover')


def main():
    completed_run(QA / RUN, f'paldea-unified-za-{RUN}', BASE_FRAMES)
    proof = sealed_receipt(RUN, EMISSION_RECEIPT)['academy_area_registry']['academy_arch_emission']
    if not proof['all_light_maps_and_stock_lighting_preserved']:
        raise ValueError('Expected the accepted native trial with its original light maps intact')
    raw = bounded_bytes(SOURCE, SOURCE_BYTES)
    blocks, source_proof = linear_blocks(raw)
    toolchain = Path(json.loads((REPO / 'crossover.local.json').read_text(encoding='utf-8-sig'))['za_ucrt']) / 'bin'
    compiler = toolchain / 'clang.exe'
    if not compiler.is_file() or not compiler.is_absolute():
        raise ValueError('The cached local Clang toolchain is unavailable')
    PRIVATE.mkdir()
    (PRIVATE / 'arch-lightmap.bc6h').write_bytes(blocks)
    exe = PRIVATE / 'decode-lightmap.exe'
    source = Path(__file__).with_name('za_academy_arch_hdr_decode.c')
    environment = os.environ.copy()
    environment['PATH'] = str(toolchain) + os.pathsep + environment.get('PATH', '')
    common = {'cwd': PRIVATE, 'env': environment, 'check': True, 'creationflags': subprocess.CREATE_NO_WINDOW}
    subprocess.run([str(compiler), '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror', str(source),
                    '-o', str(exe), '-ld3d11', '-ld3dcompiler_47'], timeout=40, **common)
    subprocess.run([str(exe), '--self-test'], timeout=10, **common)
    observed = subprocess.run([str(exe), '--decode'], timeout=35, capture_output=True, text=True, **common)
    decoded = json.loads(observed.stdout)
    if (decoded.get('width'), decoded.get('height'), decoded.get('layers'), decoded.get('exact_rgba16f_bytes')) != (512, 512, 2, RGBA_BYTES):
        raise ValueError('The exact WARP texture extent was not confirmed')
    linear = bounded_bytes(PRIVATE / 'arch-lightmap-orig.rgba16f', RGBA_BYTES)
    gained, gain_proof = attenuate(linear)
    if (gain_proof['per_layer_original_hdr_rgb_count'] != tuple(decoded['hdr_rgb_samples'])
            or sha256(bounded_bytes(SOURCE, SOURCE_BYTES)).hexdigest() != SOURCE_SHA):
        raise ValueError('HDR counts or the protected original lightmap differ from the decode proof')
    (PRIVATE / 'arch-lightmap-gain.rgba16f').write_bytes(gained)
    report = {'kind': 'academy_original_arch_lightmap_hdr_decode', 'native_material_receipt_sha256': EMISSION_RECEIPT,
              **source_proof, **decoded, **gain_proof, 'original_bntx_unchanged': True}
    (PRIVATE / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
