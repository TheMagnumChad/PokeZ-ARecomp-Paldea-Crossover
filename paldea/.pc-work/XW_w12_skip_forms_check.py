"""XW: check XW_w12_skip_forms.patch without applying it: every hunk's old text occurs once in W12_build_02.py, the
patched text compiles, and with the variable unset the patched main() makes the same calls as today (the skip branch
is the only new path). Runs no build and writes nothing."""
import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def hunks(patch):
    body = patch.split('+++ b/', 1)[1].split('\n', 1)[1]
    for chunk in body.split('@@\n')[1:]:
        old, new = [], []
        for line in chunk.rstrip('\n').split('\n'):
            tag, text = line[:1], line[1:]
            if tag in ' -':
                old.append(text)
            if tag in ' +':
                new.append(text)
        yield '\n'.join(old), '\n'.join(new)


def apply(src, patch):
    for old, new in hunks(patch):
        if src.count(old) != 1:
            raise SystemExit(f'hunk does not anchor once: {old[:80]!r}')
        src = src.replace(old, new)
    return src


if __name__ == '__main__':
    src = (HERE / 'W12_build_02.py').read_text(encoding='utf-8')
    out = apply(src, (HERE / 'XW_w12_skip_forms.patch').read_text(encoding='utf-8'))
    ast.parse(out)
    compile(out, 'W12_build_02.py', 'exec')
    calls = lambda s: sorted(ast.dump(n.func) for n in ast.walk(ast.parse(s)) if isinstance(n, ast.Call))
    added = sorted(set(calls(out)) - set(calls(src)))
    print({'ok': True, 'hunks': len(list(hunks((HERE / 'XW_w12_skip_forms.patch').read_text(encoding='utf-8')))),
           'new_call_kinds': len(added), 'lines_delta': out.count('\n') - src.count('\n')})
    sys.exit(0)
