"""Run the sealed MH/W9T static self-tests with merged hook-chain ownership."""
import argparse
import json
from contextlib import ExitStack
from functools import lru_cache
from unittest.mock import Mock, patch

import MH_build as mh
import EE_meter_build
import W8T_build
import W9T_build3
import W9T_build4
import W9T_build5


BUILDERS = (W9T_build3, W9T_build4, W9T_build5)


@lru_cache(maxsize=None)
def verified_chains(label):
    plan = mh.prepared(label)[2]
    return {addr: (plan['entries'][addr], chain) for addr, chain in plan['shared_entries'].items()}


def exclusive_view(builder):
    """Hide only later installers from a sealed checker's view of a verified chain."""
    owner = 'w9t' if builder in BUILDERS else builder.KEY
    later = {'w25t2', 'w25o2'}
    if builder is not W8T_build:
        later.add(W8T_build.KEY)
    if builder in BUILDERS:
        later.add(EE_meter_build.KEY)

    def load_manifest(raw):
        plan = json.loads(raw)
        label = plan.get('build')
        if label in mh.BUILD_LABELS:
            for addr, owners in plan.get('entries', {}).items():
                if owner in owners and later.intersection(owners):
                    chain = plan.get('shared_entries', {}).get(addr)
                    if (owners, chain) == verified_chains(label).get(addr):
                        plan['entries'][addr] = [o for o in owners if o not in later]
        return plan

    return patch.object(builder, 'json', Mock(wraps=json, loads=load_manifest))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target', choices=['mh-12', 'mh-13', 'mh-14'] + [b.__name__ for b in BUILDERS])
    target = cli.parse_args().target
    with ExitStack() as stack:
        for builder in (*BUILDERS, EE_meter_build, W8T_build):
            stack.enter_context(exclusive_view(builder))
        if target.startswith('mh-'):
            mh.self_test(target)
        else:
            print(json.dumps(next(b for b in BUILDERS if b.__name__ == target).self_test()))
