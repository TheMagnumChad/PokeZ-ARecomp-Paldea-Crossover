"""Print regression spec paths or record a finished shared-build run."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

import WD_promote as WD

DATA = WD.VX.HERE / 'WD_regress.json'
CAP = 30 * 60


def spec_path(row):
    return Path(row['spec']).resolve()


def load():
    data = WD.read(DATA)
    features = data['features']
    entries = [data['boot'], *features.values()]
    for row in entries:
        WD.need(Path(row['spec']).is_absolute() and spec_path(row).is_file(), f'invalid regression spec: {row["spec"]}')
        WD.need(type(row['seconds']) is int and row['seconds'] > 0, 'regression time must be a positive integer')
    for name, row in features.items():
        WD.need(name != 'boot' and spec_path(row) != spec_path(data['boot']) and row['files']
                and all(WD.member(r) for r in row['files']), f'{name}: invalid regression dependencies or boot spec')
    return data


def touched(promotion):
    return {row['path'].casefold() for row in promotion['paths']}


def configured(promotion):
    data = load()
    row = data['features'].get(promotion['layer'])
    WD.need(row and touched(promotion).intersection(r.casefold() for r in row['files']),
            f'register {promotion["layer"]} and its regression dependencies in WD_regress.json before executing')


def get_promotion(log, name):
    matches = [row for row in log if row.get('kind') != 'host'   # VQ94: host promotions carry no layer/candidate/paths
               and name in (row['id'], row['candidate'], row['layer']) and row['status'] != 'rolled_back']
    WD.need(matches, f'unknown active promotion: {name}')
    return matches[-1]


def selected(data, log, after=None):
    live = [(i, p) for i, p in enumerate(log, 1) if p['status'] in ('promoted', 'validated') and p.get('kind') != 'host']
    names = {p['layer'] for _, p in live}
    rows = {'boot': data['boot']}
    if after is not None:
        paths = touched(after)
        names.add(after['layer'])
    for name, row in data['features'].items():
        if name in names and (after is None or paths.intersection(r.casefold() for r in row['files'])):
            rows[name] = row
    WD.need(names <= data['features'].keys(), 'a promoted layer is missing from the regression set')
    return rows


def queue(rows):
    specs = {}
    for row in rows.values():
        path = spec_path(row)
        specs[path] = max(specs.get(path, 0), row['seconds'])
    return specs


def batch(log, rows):
    if sum(queue(rows).values()) <= CAP:
        return rows
    kept = {'boot': rows['boot']}
    for name, row in rows.items():
        if name == 'boot':
            continue
        last = row.get('last_pass') or {}
        files = {r.casefold() for r in row['files']}
        if not last or any(p.get('kind') != 'host' and files & touched(p) and (
            (i > last['promotion_count'] and p['status'] in ('promoted', 'validated'))
            or (p['status'] == 'rolled_back' and i == last['promotion_count']
                and datetime.fromisoformat(p['rolled_back']) >= datetime.fromisoformat(last['date']))
        ) for i, p in enumerate(log, 1)):
            kept[name] = row
    seconds = sum(queue(kept).values())
    WD.need(seconds <= CAP, f'changed or unverified regressions total {seconds}s; combine specs before queuing')
    return kept


def record(label):
    data, log = load(), WD.history()
    shared, overlay, passed, boot = WD.mounted_run(label)
    pin = WD.pin_id(shared['pin'])
    WD.need(passed and WD.current() == pin, f'{label}: expected a finished passing verdict on the current pin')
    pending = log[-1] if log and log[-1]['status'] == 'promoted' else None
    WD.need(not log or log[-1]['status'] not in ('applying', 'rolling_back'), 'promotion transaction is incomplete')
    rows = selected(data, log)
    matches = {name: row for name, row in rows.items() if WD.read(spec_path(row))['label'] == label}
    WD.need(matches, f'{label}: no active regression spec has that label')
    WD.need(('boot' in matches) == (boot is not None) and (boot is None or (boot['label'] == label and boot['passed'] is True)),
            f'{label}: run type or boot verdict does not match the regression spec')
    profile = WD.RUNS / label / 'profile.json'
    spec = WD.read(profile)
    when = datetime.fromtimestamp(profile.stat().st_mtime, timezone.utc)
    overlay_paths = {r.casefold() for r in overlay}
    disabled = set(shared.get('mods_off', []))
    for name, row in matches.items():
        registered = WD.read(spec_path(row))
        WD.need(registered.get('purpose', '') == spec.get('purpose', ''), f'{label}: spec purpose disagrees with run')
        relevant = ({r.casefold() for r in row['files']} if name != 'boot'
                    else touched(pending) if pending else set())
        WD.need(not (relevant & overlay_paths), f'{label}: regression for {name} overlays dependency files')
        WD.need(not any(p.get('kind') != 'host' and p['status'] in ('promoted', 'validated') and p['mod'] in disabled
                        and relevant & touched(p) for p in log), f'{label}: a regression dependency mod was disabled')
        row['last_pass'] = {'date': when.isoformat(), 'label': label, 'build_pin': pin, 'promotion_count': len(log)}
    WD.save(DATA, data)
    if pending:
        need_rows = selected(data, log, pending)
        if all((last := row.get('last_pass')) and last['build_pin'] == pin
               and last['promotion_count'] == len(log)
               and datetime.fromisoformat(last['date']) >= datetime.fromisoformat(pending['date'])
               for row in need_rows.values()):
            pending.update(status='validated', validated=WD.date())
            WD.save(WD.LOG, log)
    print(f'Recorded {label}' + (f'; {pending["id"]} validated' if pending and pending['status'] == 'validated' else ''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--after', metavar='PROMOTION')
    mode.add_argument('--batch', action='store_true')
    mode.add_argument('--record', metavar='LABEL')
    args = parser.parse_args()
    try:
        if args.record:
            with WD.mutation_guard():
                record(args.record)
        else:
            data, log = load(), WD.history()
            after = get_promotion(log, args.after) if args.after else None
            rows = selected(data, log, after)
            if args.batch:
                rows = batch(log, rows)
            for path in queue(rows):
                print(path)
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, TypeError) as exc:
        print(f'WD regression refused: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
