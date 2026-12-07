"""Select a closed merged host whose play and continue smoke receipts still agree."""
import argparse
import json
import re


def passes(play, resume, stamp):
    return (play['leg'] == 'play' and resume['leg'] == 'continue'
            and play['stack_stamp'] == resume['stack_stamp'] == stamp
            and play['mount_stamp'] == resume['mount_stamp']
            and play['output_main_sha256'] == resume['input_main_sha256'])


def smoke_revisions(qa, revision):
    prefix = 'mh-smk-play-'
    return sorted(path.name[len(prefix):] for path in qa.glob(prefix + revision + '*')
                  if re.fullmatch(prefix + re.escape(revision) + r'[a-z0-9-]*', path.name)
                  and (path / 'AV_receipt.json').is_file())


def check_smoke_release(av, label):
    # The run profile must close the exact leg that produced this QA receipt.
    proof = av.read(av.PRIVATE / 'runs' / label / 'profile.json')
    av.require(proof['label'] == label and proof['status'] == 'passed' and proof['exit_code'] == 0
               and proof['all_children_exited'] is True and proof['lease_released'] is True,
               f'{label} did not pass and release')


def regress_revisions(qa, job):
    """Lumiose regression revisions (TB): mh-lum-play-<NN><letters> directories with a QA receipt."""
    prefix = 'mh-lum-play-'
    found = re.fullmatch(r'mh-(\d+)', job)
    if found is None:   # lettered host labels (mh-19b) have no regression pair
        return []
    number = found[1]
    return sorted(path.name[len(prefix):] for path in qa.glob(prefix + number + '*')
                  if re.fullmatch(prefix + number + r'[a-z]*', path.name) and (path / 'AV_receipt.json').is_file())


def regress_ok(smoke, job, pin):
    """A promotable label also needs a passed TB Lumiose regression pair on the same build, route and Save chain."""
    import TB_lumiose_regress as tb
    for revision in regress_revisions(smoke.av.QA, job):
        suffix = revision[len(re.fullmatch(r'mh-(\d+)', job)[1]):]
        labels = tb.labels(job, suffix)
        try:
            for label in labels.values():
                check_smoke_release(smoke.av, label)
            play, resume = (smoke.av.read(smoke.av.QA / label / 'AV_receipt.json') for label in labels.values())
            cases = tb.build_cases(smoke.cases(pin, job, labels), job, labels)
            _, stamp = smoke.stamp_of(cases)
            if not passes(play, resume, stamp):
                continue
            route = tb.route_sha(cases)
            for leg, label in labels.items():
                result = smoke.av.read(smoke.av.PRIVATE / 'runs' / label / 'TB_result.json')
                if not (result['build'] == job and result['leg'] == leg and result['label'] == label
                        and result['route_sha256'] == route and result['stack_stamp'] == stamp
                        and result['gate_lines'] >= 1 and result['module_lines'] == 0):
                    break
            else:
                return labels
        except (ValueError, OSError, KeyError, TypeError, AssertionError):
            continue
    return None


def select_host(report=None):
    import MH_smoke as smoke
    from W21_launch import has_bc6, host_manifest

    def revision_key(label):
        number, suffix = re.fullmatch(r'mh-(\d+)([a-z]*)', label).groups()
        return int(number), suffix

    # MH reserves smoke revision 25 for the egg host.
    smoke_runs = {'mh-24': '25', **smoke.SMOKE_RUNS}
    for job in sorted(smoke_runs, key=revision_key, reverse=True):
        build_receipt = smoke.av.PRIVATE / f'za-{job}' / 'receipt.json'
        if not build_receipt.is_file():
            continue
        try:
            build = smoke.av.read(build_receipt)
            if build.get('build') != job or build.get('kind') != smoke.HOST_KIND or build.get('passed') is not True:
                continue
            revisions = smoke_revisions(smoke.av.QA, smoke_runs[job])
            if not revisions:
                continue
            if not has_bc6(host_manifest(job)):
                continue
            pin = smoke.host_pin(job)
            if pin is None:
                continue
        except (ValueError, OSError, KeyError, TypeError, AttributeError):
            continue
        for revision in revisions:
            labels = {'play': f'mh-smk-play-{revision}', 'continue': f'mh-smk-cont-{revision}'}
            try:
                for label in labels.values():
                    check_smoke_release(smoke.av, label)
                    smoke.log_checks(label, job)
                play, resume = (smoke.av.read(smoke.av.QA / label / 'AV_receipt.json') for label in labels.values())
                cases = smoke.cases(pin, job, labels)
                _, stamp = smoke.stamp_of(cases)
                if not passes(play, resume, stamp):
                    continue
            except (ValueError, OSError, KeyError, TypeError):
                continue
            regress = regress_ok(smoke, job, pin)
            if regress is None:
                break   # smoke passed but no passed Lumiose regression (TB): not promotable, try the next host
            if report:
                report(f'Local W21 selection: {job} is the newest BC6 host with a verified build, '
                       f'matching passed smokes {labels["play"]} and {labels["continue"]}, '
                       f'and passed Lumiose regression {regress["play"]} and {regress["continue"]}')
            return cases['stack']['host']
    raise ValueError('No sealed BC6 merged host has matching smoke and Lumiose regression pairs')


def report_selection():
    try:
        select_host(report=print)
    except ValueError as exc:
        print(f'Local W21 selection: unavailable ({exc})')


def check():
    play = dict(leg='play', stack_stamp='s', mount_stamp='m', output_main_sha256='save')
    resume = dict(leg='continue', stack_stamp='s', mount_stamp='m', input_main_sha256='save')
    assert passes(play, resume, 's')
    for key in resume:
        assert not passes(play, dict(resume, **{key: 'other'}), 's')
    print('Merged host smoke receipt pairing passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    check()
    report_selection()
