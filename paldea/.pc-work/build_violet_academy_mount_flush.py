"""Relink one private Violet archive observer with an opt-in sampler flush."""

import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess

from build_violet_reference_pack_trace import (
    FONTS, PRIVATE, PROBE as BASE, REPLACED, SIDECARS, STAGE, STOCK_BUILD_ID, TERA,
    digest, junction, link_inputs, read_json, require, stamp, stock_objects,
)
from violet_input_coverage_probe import LINK_JOB, completed


PROBE = PRIVATE / 'violet-reference-mount-flush-01'
RUN_LABEL = 'academy-mount-flush-01'
OUTPUT = BASE / 'qa' / f'bedroom-route-{RUN_LABEL}' / 'mount-sampler.txt'
FOOT_PROBE = PRIVATE / 'violet-reference-foot-flush-01'
FOOT_RUN_LABEL = 'academy-foot-flush-01'
FOOT_OUTPUT = BASE / 'qa' / f'bedroom-route-{FOOT_RUN_LABEL}' / OUTPUT.name
SOURCE = Path(__file__).with_name('violet_academy_mount_sampler_flush.c')
WRAP = '-Wl,--wrap=prof_sampler_frame'
ENV = 'TOTK_PALDEA_ACADEMY_MOUNT_FLUSH'
MARKER = '[host] Paldea Academy mount sampler: flush returned at present 4200'
BASE_SHA = '2493f6907c35452386249760dbbeb5e86deff0cd385743bdc3ac9e15591016ee'
ROMFS_OBJECT_SHA = '83b8fc79c6cd89da99a3f9cebf6dc637d952161a042fb63700c6c5cabae31678'
RESPONSE_SHA = '84f5a69ce6146cc71325a1e3cc73413927f005374bbf53692eed04b497c7260d'
WRAP_TEST_SHA = '7203d44a8a52ff27722738a89a51d7ca057fe5c87915d857bdac9251dd48b850'
RUNTIME_SHA = '346c128ef31e689ea409270704dc04982b674ace66ab8a5e206cc4d6b9062b0a'
MOUNT_BUILD_SHA = 'f4d22fd2fe568332e7a4f194bc2a382068864755a568514a5f81466043fd4afa'
MOUNT_RUN_SHA = 'd5940752841e3278ef9a934a3d5d59dd37343f3ceae5cc635dc91418906bc91a'


def target_paths(foot):
    return (FOOT_PROBE, FOOT_RUN_LABEL, FOOT_OUTPUT) if foot else (PROBE, RUN_LABEL, OUTPUT)


def compiled_source(output):
    define = '#define PALDEA_MOUNT_PROFILE_PATH ' + json.dumps(output.as_posix()) + '\n'
    return define.encode('ascii') + SOURCE.read_bytes()


def response_bytes(paths):
    return ''.join(f'"{path.as_posix()}"\r\n' for path in paths).encode('utf-8')


def build(*, foot=False):
    probe, _, output = target_paths(foot)
    fixture = completed(LINK_JOB).with_name('child.log')
    completed('paldea-violet-reference-pack-trace-build-01')
    stock = STAGE / 'state/violet' / STOCK_BUILD_ID / 'build'
    previous = read_json(BASE / 'receipt.json')
    romfs_obj, base_rsp, base_exe = (BASE / name for name in ('romfs.o', 'relink.rsp', 'totk.exe'))
    library = TERA / 'runtime/libtotkrt.a'
    require(stock.resolve(strict=True) == stock and probe.resolve() == probe
            and previous['kind'] == 'violet_reference_pack_trace_relink' and previous['stock_inputs_unchanged'] is True
            and (previous['stock_build'], previous['probe_sha256'], previous['response_sha256'], previous['replaced_object'])
            == (STOCK_BUILD_ID, BASE_SHA, RESPONSE_SHA, REPLACED)
            and previous['stock_objects_verified'] == 410 and previous['stock_objects_linked'] == 409
            and previous['stock_sha256'][str(library)] == RUNTIME_SHA
            and all((BASE / name).samefile(stock / name) for name in (*SIDECARS, 'romfs-index.bin'))
            and (BASE / 'shared-fonts').resolve(strict=True) == FONTS, 'Expected the exact completed archive probe.')
    expected = {base_exe: BASE_SHA, romfs_obj: ROMFS_OBJECT_SHA, base_rsp: RESPONSE_SHA,
                fixture: WRAP_TEST_SHA, library: RUNTIME_SHA,
                stock / 'totk.exe': previous['stock_sha256'][str(stock / 'totk.exe')]}
    require(all(path.resolve(strict=True) == path and digest(path) == sha for path, sha in expected.items()),
            'A sealed input stock binary, observer object or linker test changed.')
    if foot:
        mount_receipt = PROBE / 'receipt.json'
        mounted = {mount_receipt: MOUNT_BUILD_SHA, OUTPUT.parent / 'receipt.json': MOUNT_RUN_SHA}
        require(all(path.resolve(strict=True) == path and digest(path) == sha for path, sha in mounted.items())
                and (PROBE / SOURCE.name).read_bytes() == compiled_source(OUTPUT),
                'The reviewed mounted provenance or exact hook source changed.')
        expected.update(mounted)
        expected[PROBE / SOURCE.name] = read_json(mount_receipt)['compiled_source_sha256']

    ninja, manifest = stock / 'build.ninja', stock / 'obj/objects.sha256'
    protected = {path: digest(path) for path in (SOURCE, ninja, manifest, TERA / 'runtime/prof.h', BASE / 'receipt.json')}
    recipe = ninja.read_text(encoding='utf-8')
    names = link_inputs(recipe, stock)
    stock_inputs = stock_objects(manifest, stock, names)
    linked = [romfs_obj if name == REPLACED else stock / 'obj' / name for name in names]
    require(len(linked) == 410 and base_rsp.read_bytes() == response_bytes(linked),
            'Expected the original ordered archive-observer link inputs.')
    settings = dict(line.split(' = ', 1) for line in recipe.splitlines()
                    if line.startswith(('cc = ', 'rtflags = ', 'ldflags = ', 'libs = ')))
    clang = TERA / 'llvm/bin/clang.exe'
    require(Path(settings['cc']) == clang and '${' not in ''.join(settings.values())
            and settings['ldflags'] == '-fuse-ld=lld -Wl,--stack,16777216 -Xlinker "--Map=$builddir/totk.map"',
            'Expected the exact cached Windows toolchain and flags.')
    rtflags, libs = (shlex.split(settings[name]) for name in ('rtflags', 'libs'))

    probe.mkdir()
    (probe / 'tmp').mkdir()
    source, obj, rsp, exe = (probe / name for name in (SOURCE.name, SOURCE.with_suffix('.o').name, 'relink.rsp', 'totk.exe'))
    source.write_bytes(compiled_source(output))
    rsp.write_bytes(response_bytes([*linked, obj]))
    env = dict(os.environ, PATH=str(clang.parent) + os.pathsep + os.environ.get('PATH', ''),
               TEMP=str(probe / 'tmp'), TMP=str(probe / 'tmp'), TMPDIR=str(probe / 'tmp'))
    for variable in ('CCC_OVERRIDE_OPTIONS', 'COMPILER_PATH', 'CPATH', 'C_INCLUDE_PATH', 'LIBRARY_PATH'):
        env.pop(variable, None)
    compile_command = [clang, *rtflags, '-c', source, '-o', obj]
    link_command = [clang, '-fuse-ld=lld', '-Wl,--stack,16777216', '-Xlinker', f'--Map={probe / "totk.map"}',
                    f'@{rsp}', WRAP, '-Wl,--whole-archive', library, '-Wl,--no-whole-archive', *libs, '-o', exe]
    for argv in (compile_command, link_command):
        subprocess.run([str(arg) for arg in argv], cwd=TERA, env=env, stdin=subprocess.DEVNULL,
                       check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    require(all(digest(path) == sha for path, sha in (expected | protected).items())
            and all(stamp(path) == previous_stamp for path, previous_stamp in stock_inputs.items())
            and rsp.read_bytes() == response_bytes([*linked, obj]), 'A protected input changed during the private relink.')
    for name in (*SIDECARS, 'romfs-index.bin'):
        os.link(stock / name, probe / name)
    junction(probe / 'shared-fonts', FONTS)
    report = {'kind': 'violet_academy_mount_sampler_additive_relink', 'stock_build': STOCK_BUILD_ID,
              'base_archive_probe_sha256': BASE_SHA, 'archive_romfs_object_sha256': ROMFS_OBJECT_SHA,
              'retained_linker_test_sha256': WRAP_TEST_SHA, 'stock_runtime_sha256': RUNTIME_SHA, 'stock_objects_verified': 410,
              'old_observer_inputs_retained': len(linked), 'stock_inputs_unchanged': True,
              'compiled_source': SOURCE.name, 'compiled_source_sha256': digest(source), 'object_sha256': digest(obj),
              'response_sha256': digest(rsp), 'probe_sha256': digest(exe), 'wrap': WRAP, 'flush_present': 4200,
              'profile_window': [3870, 4090], 'profile_path': str(output), 'runtime_verified': False}
    if foot:
        report.update(matched_mount_build_receipt_sha256=MOUNT_BUILD_SHA, matched_mount_run_receipt_sha256=MOUNT_RUN_SHA)
    with (probe / 'receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--foot', action='store_true')
    build(foot=parser.parse_args().foot)
