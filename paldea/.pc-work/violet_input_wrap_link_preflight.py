"""Compile and run only the synthetic Violet input linker fixture under the private slot."""

import argparse
import os
from pathlib import Path
import re
import subprocess


ROOT = Path('D:/Games/Paldea')
TERA = ROOT / 'Tera/Tera-Setup'
TOOLCHAIN = TERA / 'llvm/bin'
SCRATCH_RUNS = ROOT / 'pc-agent-20261114/scratch/runs'
SOURCE = Path(__file__).with_name('violet_input_wrap_link_fixture.c').resolve()

# Tera build_game.py Windows runtime flags, with the reference adapter's default v3.
COMPILE = ('-O2', '-g', '-Wall', '-fno-strict-aliasing', '-march=x86-64-v3',
           '-D_WIN32_WINNT=0x0A00', '-DRT_CPU_LEVEL=3', '-I', str(TERA / 'runtime'))
LINK = ('-fuse-ld=lld', '-Wl,--stack,16777216', '-Xlinker', '--Map=fixture.map')


def main(expect_same_tu_wrap=False):
    temporary = Path(os.environ['TEMP'])
    if (temporary.name != 'tmp' or temporary.parent.parent != SCRATCH_RUNS
            or not re.fullmatch(r'[0-9a-f]{16}', temporary.parent.name)
            or temporary.resolve(strict=True) != temporary):
        raise ValueError('Use the ordinary runner’s private D scratch directory.')
    output = temporary / 'violet-input-wrap'
    output.mkdir()
    env = dict(os.environ, PATH=str(TOOLCHAIN) + os.pathsep + os.environ.get('PATH', ''))
    for name in ('CCC_OVERRIDE_OPTIONS', 'COMPILER_PATH', 'CPATH', 'C_INCLUDE_PATH', 'LIBRARY_PATH'):
        env.pop(name, None)

    def run(argv):
        subprocess.run(argv, cwd=output, env=env, stdin=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW, check=True, timeout=10)

    clang = str(TOOLCHAIN / 'clang.exe')
    expectation = ['-DFIXTURE_EXPECT_SAME_TU_WRAP=1'] if expect_same_tu_wrap else []
    for role in ('provider', 'archive_caller', 'driver'):
        run([clang, *COMPILE, *expectation, f'-DFIXTURE_{role.upper()}', '-c', str(SOURCE), '-o', f'{role}.o'])
    run([str(TOOLCHAIN / 'llvm-ar.exe'), 'rcs', 'fixture.a', 'provider.o', 'archive_caller.o'])
    (output / 'fixture.rsp').write_text('driver.o\n', encoding='ascii')
    run([clang, *LINK, '@fixture.rsp', '-Wl,--wrap=input_poll', '-Wl,--whole-archive',
         'fixture.a', '-Wl,--no-whole-archive', '-o', 'fixture.exe'])
    run([str(output / 'fixture.exe')])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expect-direct-same-tu-wrap', action='store_true')
    main(parser.parse_args().expect_direct_same_tu_wrap)
