"""Relink one private pass-through input observer, then replay the existing Violet language confirmation."""

import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess

from build_violet_reference_pack_trace import (
    FONTS, PRIVATE, SIDECARS, STAGE, STOCK_BUILD_ID, STOCK_ROMFS_SHA256, TERA,
    digest, junction, link_inputs, read_json, require, stamp, stock_objects,
)
from run_violet_reference_qa import (
    CONFIRM_FRAMES, CONFIRM_HOLD, CONFIRM_TICK, confirmation_baseline, confirmation_delivery,
    isolated_hold, png_complete, verify_build,
)


PROBE = PRIVATE / 'violet-reference-input-coverage-01'
OUT = PROBE / 'qa/confirm-language-01'
SCRIPT = OUT / 'input.txt'
SOURCE = Path(__file__).with_suffix('.c')
EXE = PROBE / 'totk.exe'
OBJECT = PROBE / 'input_coverage.o'
RESPONSE = PROBE / 'relink.rsp'
BUILD_JOB = 'paldea-violet-reference-input-coverage-build-01'
LINK_JOB = 'paldea-violet-reference-input-wrap-link-02'
OPT_IN = {'TOTK_PALDEA_VIOLET_INPUT_COVERAGE': 'confirm-language-a'}
MARKER = '[host] paldea violet input coverage: stock a only'
WRAP = '-Wl,--wrap=input_poll'
KIND = 'violet_reference_input_coverage_additive_relink'


def completed(job):
    path = PRIVATE / 'runs' / job / 'profile.json'
    result = read_json(path)
    require((result['label'], result['status'], result['exit_code']) == (job, 'passed', 0)
            and result['all_children_exited'] and result['lease_released'], 'Expected a completed ordinary slot.')
    return path


def stock_context():
    stage, stock, exefs, romfs, bound = verify_build('01')
    fingerprints = {name: digest(path) for name, path in bound.items()}
    require(stage == STAGE and stock.parent.name == STOCK_BUILD_ID, 'Expected the exact stock Violet reference.')
    baseline = confirmation_baseline(stage, STOCK_BUILD_ID, fingerprints)
    romfs_source = TERA / 'runtime/romfs.c'
    extra = [romfs_source, stock / 'build.ninja', stock / 'obj/objects.sha256', stock / 'romfs_config.h',
             stock / 'obj/runtime/inputs.sha256', stage / 'qa/first-boot-01/receipt.json',
             TERA / 'runtime/input.h', TERA / 'runtime/host.h', TERA / 'runtime/platform/platform.h']
    protected = {str(path): digest(path) for path in extra}
    require(protected[str(romfs_source)] == STOCK_ROMFS_SHA256, 'Stock archive source changed.')
    return stock, exefs, romfs, bound, fingerprints, baseline, protected


def source_bytes():
    return ('#define PALDEA_VIOLET_INPUT_SCRIPT_PATH ' + json.dumps(SCRIPT.as_posix()) + '\n').encode() + SOURCE.read_bytes()


def build_probe():
    link_receipt = completed(LINK_JOB)
    rows = [json.loads(line) for line in link_receipt.with_name('child.log').read_text(encoding='utf-8').splitlines()]
    require(rows == [dict(archive_wrapper_calls=1, archive_real_calls=1, archive_outputs_preserved=1,
                          same_tu_wrapper_calls=1, same_tu_real_calls=1, same_tu_outputs_preserved=1),
                     dict(inlined_wrapper_calls=0, inlined_real_body_calls=1, inlined_outputs_preserved=1)],
            'Expected the exact synthetic direct-wrap and inlined-negative results.')
    stock, _, _, bound, fingerprints, _, protected = stock_context()
    ninja = stock / 'build.ninja'
    recipe = ninja.read_text(encoding='utf-8')
    names = link_inputs(recipe, stock)
    checked = stock_objects(stock / 'obj/objects.sha256', stock, names)
    clang = TERA / 'llvm/bin/clang.exe'
    settings = dict(line.split(' = ', 1) for line in recipe.splitlines()
                    if line.startswith(('cc = ', 'rtflags = ', 'ldflags = ', 'libs = ')))
    require(len(checked) == 410 and PROBE.resolve() == PROBE and Path(settings['cc']) == clang
            and '${' not in ''.join(settings.values())
            and settings['ldflags'] == '-fuse-ld=lld -Wl,--stack,16777216 -Xlinker "--Map=$builddir/totk.map"',
            'The verified private destination, compiler or link plan changed.')
    rtflags, libs = (shlex.split(settings[key]) for key in ('rtflags', 'libs'))

    PROBE.mkdir()
    (PROBE / 'qa').mkdir()
    source = PROBE / SOURCE.name
    source.write_bytes(source_bytes())
    env = dict(os.environ, PATH=str(clang.parent) + os.pathsep + os.environ.get('PATH', ''))
    subprocess.run([str(clang), *rtflags, '-c', str(source), '-o', str(OBJECT)],
                   cwd=TERA, env=env, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    linked = [stock / 'obj' / name for name in names] + [OBJECT]
    RESPONSE.write_text(''.join(f'"{path.as_posix()}"\n' for path in linked), encoding='utf-8')
    added_sha = digest(OBJECT)
    subprocess.run([str(clang), '-fuse-ld=lld', '-Wl,--stack,16777216', '-Xlinker', f'--Map={PROBE / "totk.map"}',
                    f'@{RESPONSE}', WRAP, '-Wl,--whole-archive', str(bound['tera_prebuilt_runtime']),
                    '-Wl,--no-whole-archive', *libs, '-o', str(EXE)],
                   cwd=TERA, env=env, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    require({name: digest(path) for name, path in bound.items()} == fingerprints
            and all(digest(Path(path)) == sha for path, sha in protected.items())
            and all(stamp(path) == old for path, old in checked.items()) and digest(OBJECT) == added_sha,
            'A stock build input or the authored object changed during the additive link.')
    for name in (*SIDECARS, 'romfs-index.bin'):
        os.link(stock / name, PROBE / name)
    junction(PROBE / 'shared-fonts', FONTS)
    report = dict(kind=KIND, stock_build=STOCK_BUILD_ID, stock_sha256=fingerprints, stock_extra_sha256=protected,
                  stock_objects_verified=len(checked), stock_objects_linked=len(linked) - 1,
                  compiled_sources=[SOURCE.name], added_object_sha256=added_sha, wrap=WRAP,
                  source_sha256=digest(source), response_sha256=digest(RESPONSE), probe_sha256=digest(EXE),
                  synthetic_slot_receipt_sha256=digest(link_receipt), stock_inputs_unchanged=True)
    publish(PROBE, report)
    return 0


def publish(directory, report):
    payload = json.dumps(report, indent=2) + '\n'
    with (directory / 'receipt.json').open('x', encoding='utf-8') as file:
        file.write(payload)
    print(payload, flush=True)


def coverage_witness(log):
    delivery = confirmation_delivery(log, SCRIPT)
    return (delivery if log.splitlines().count(MARKER) == 1
            and log.splitlines().count('[host] input: disabled (totk_input=none)') == 1 else None)


def confirm():
    completed(BUILD_JOB)
    stock, exefs, romfs, bound, fingerprints, baseline, protected = stock_context()
    receipt = read_json(PROBE / 'receipt.json')
    require(receipt['kind'] == KIND and receipt['stock_build'] == STOCK_BUILD_ID and receipt['stock_inputs_unchanged']
            and (receipt['stock_objects_verified'], receipt['stock_objects_linked']) == (410, 410)
            and receipt['stock_sha256'] == fingerprints and receipt['stock_extra_sha256'] == protected
            and receipt['synthetic_slot_receipt_sha256'] == digest(completed(LINK_JOB))
            and receipt['compiled_sources'] == [SOURCE.name] and receipt['wrap'] == WRAP
            and (PROBE / SOURCE.name).read_bytes() == source_bytes()
            and digest(PROBE / SOURCE.name) == receipt['source_sha256']
            and digest(OBJECT) == receipt['added_object_sha256'] and digest(RESPONSE) == receipt['response_sha256']
            and EXE.resolve(strict=True) == EXE and digest(EXE) == receipt['probe_sha256']
            and all((PROBE / name).samefile(stock / name) for name in (*SIDECARS, 'romfs-index.bin'))
            and (PROBE / 'shared-fonts').resolve(strict=True) == FONTS and OUT.resolve() == OUT,
            'Use only the completed additive sibling and fresh private confirmation profile.')
    OUT.mkdir()
    for name in ('profile', 'frames', 'tmp', 'appdata', 'localappdata', 'mods'):
        (OUT / name).mkdir()
    script = f'{CONFIRM_TICK} A {CONFIRM_HOLD}\n'.encode('ascii')
    SCRIPT.write_bytes(script)
    first, last = CONFIRM_FRAMES[0], CONFIRM_FRAMES[-1]
    step = CONFIRM_FRAMES[1] - first
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(
        ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'SDL_', 'PYTHONPATH', 'PYTHONHOME'))}
    env.update(TOTK_BACKGROUND_WINDOW='1', TOTK_INPUT='none', TOTK_AUDIO='none', TOTK_VOLUME='0',
               TOTK_WINDOW_SIZE='960x540', TOTK_FULLSCREEN='0', TOTK_DISCORD_RPC='0', TOTK_LANG='en-US',
               TOTK_SHOTS=f'{first}-{last}:{step}', TOTK_SHOTS_DIR=str(OUT / 'frames'), SDL_AUDIODRIVER='dummy',
               TOTK_ROMFS_INDEX=str(bound['runtime_romfs_index']), TOTK_ROMFS_PROOF_DIR=str(OUT),
               TOTK_MODS_DIR=str(OUT / 'mods'), TOTK_XLATE=str(stock / 'totk_xlate.exe'),
               TOTK_SHADER_CACHE=str(OUT / 'shader-cache'), TOTK_PIPELINE_CACHE=str(OUT / 'pipeline-cache.bin'),
               TEMP=str(OUT / 'tmp'), TMP=str(OUT / 'tmp'), TMPDIR=str(OUT / 'tmp'),
               APPDATA=str(OUT / 'appdata'), LOCALAPPDATA=str(OUT / 'localappdata'),
               TOTK_INPUT_SCRIPT=SCRIPT.as_posix(), **OPT_IN)
    command = [str(EXE), '--exefs', str(exefs), '--romfs', str(romfs), '--profile', str(OUT / 'profile')]
    frames = [OUT / 'frames' / f'f{index:05}.png' for index in CONFIRM_FRAMES]
    image = romfs / 'romfs.bin'
    image_before = stamp(image)
    run = isolated_hold(command, OUT, env, frames, 165)
    log = (OUT / 'game.log').read_text(encoding='utf-8', errors='replace').replace('\\', '/').casefold()
    observed = coverage_witness(log)
    captures = {frame.name: digest(frame) for frame in frames if png_complete(frame)}
    passed = (observed is not None and len(captures) == len(frames) and SCRIPT.read_bytes() == script
              and run.get('explicit_private_desktop_requested') is True
              and run.get('global_input_or_desktop_switch') is False
              and (run.get('supervisor_stopped_owned_title_hold') is True or run.get('exit_code') == 0)
              and 'audio: totk_audio=none: mixing without a device' in log
              and f'romfs index {bound["runtime_romfs_index"].as_posix()}: sha-256 ok'.casefold() in log
              and f'romfs image {image.as_posix()}: size ok'.casefold() in log and stamp(image) == image_before
              and {name: digest(path) for name, path in bound.items()} == fingerprints
              and digest(EXE) == receipt['probe_sha256'])
    publish(OUT, dict(run, kind='violet_reference_input_passthrough_coverage', passed=passed, baseline=baseline,
                      launch_command=command, probe_sha256=receipt['probe_sha256'], frame_sha256=captures,
                      observed_script_a=observed, input_marker_count=log.splitlines().count(MARKER),
                      visual_next_screen_review_required=True))
    return 0 if passed else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('build', 'confirm'))
    raise SystemExit(build_probe() if parser.parse_args().mode == 'build' else confirm())
