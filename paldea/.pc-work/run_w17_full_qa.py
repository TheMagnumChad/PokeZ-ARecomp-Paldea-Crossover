"""TR-W17-4 (CLAUDE-W17-HANDOFF.md): run the direct-build Pokédex host private/w17-dex-views-host-01
(`W17_dex_views.py build`, job paldea-unified-za-w17-dex-views-host-01-build) with the lead region runner.
usage: run_w17_full_qa.py <plan.json> [all] [--w12-02|--w12-qb-01]
Without --w12-02 this is unchanged (W12 -01 via za_w17_layer). With --w12-02 the layer is W17_w12_02
(w12-sv-pokemon-02 mounted as w12-sv-pokemon, then W17_mount), through run_w17_flags_qa.run(flags=False)."""
import sys
from unittest.mock import patch
import run_w17_region_lead_qa as base

OUT = base.views.PRIVATE / 'w17-dex-views-host-01'
BUILD_JOB = 'paldea-unified-za-w17-dex-views-host-01-build'

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a not in ('--w12-02', '--w12-qb-01')]
    unlock = base.ALL if args[1:] == ['all'] else ''
    if '--w12-qb-01' in sys.argv:
        import run_w17_flags_qa
        raise SystemExit(run_w17_flags_qa.run(args[0], '', unlock=unlock, w12_02=True, w12_qb_01=True, flags=False))
    if '--w12-02' in sys.argv:
        import run_w17_flags_qa
        raise SystemExit(run_w17_flags_qa.run(args[0], '', unlock=unlock, w12_02=True, flags=False))
    with patch.multiple(base, OUT=OUT, BUILD_JOB=BUILD_JOB):
        raise SystemExit(base.run(args[0], unlock))
