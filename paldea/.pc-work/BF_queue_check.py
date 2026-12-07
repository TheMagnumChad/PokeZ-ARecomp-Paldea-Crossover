"""Print static preflight results for a lead queue with one spec path per line."""

import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from BF_spec_lint import lint_spec, windows_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('queue', type=Path)
    args = parser.parse_args()
    try:
        lines = args.queue.read_text(encoding='utf-8-sig').splitlines()
    except (OSError, ValueError) as error:
        parser.error(str(error))

    failed = warned = total = 0
    print('STATUS   SPEC | DETAIL')
    for line in lines:
        entry = line.strip()
        if not entry or entry.startswith('#'):
            continue
        try:
            # The lead queues repository-relative paths in a queue stored on D:.
            path = windows_path(entry, Path.cwd())
            if not path.is_file():
                path = next((candidate for base in (Path(__file__).resolve().parents[1], args.queue.parent)
                             if (candidate := windows_path(entry, base)).is_file()), path)
            problems, warnings = lint_spec(path)
            name = path.name
        except (OSError, ValueError) as error:
            problems = [str(error)]
            warnings = []
            name = entry
        total += 1
        failed += bool(problems)
        warned += bool(warnings)
        messages = problems + [f'warning: {warning}' for warning in warnings]
        detail = f" | {'; '.join(messages)}" if messages else ''
        print(f"{'PROBLEM' if problems else 'OK':8} {name}{detail}")

    print(f'{total} checked, {failed} with problems, {warned} with warnings')
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
