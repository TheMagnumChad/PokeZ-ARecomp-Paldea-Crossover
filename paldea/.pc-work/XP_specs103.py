"""XP round 33: census of the whole-tile collision request (not queued). Clone of vhn-91fx (FULL travel start, host za-mh-75).
  92xu  + LARECOMP_SAMPLE=55,45 + LARECOMP_SAMPLE_EXEC=all: every running thread's native stack at ~1 kHz from 55 s to 100 s
        wall (91fx: near chunks 71.9 s, arrival freeze 75.8-85.0, bulk p1c0401/p1c0501/wcl reads 84.1-86.3 s), written to
        <cwd>/build/stacks.txt (cwd = the runner's REPO: copy it into the run folder right after the run; one native job at a time).
        romfs-reads.log is on in every VH run (class + burst times). VH_PROFILE dropped (battle window; not needed).
Usage: XP_specs103.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
print(clone('91fx', '92xu', 'XP 92xu: census of the caller of the whole-tile collision request (p1c0401 895 / p1c0501 222 / '
            'p1_wrld_wcl). Stack samples 55-100 s wall on every thread; the stacks on the loader thread(s) during the bulk read '
            'burst and the game thread during the arrival freeze name the requester. Valid only if VQ_load_class says FULL '
            '(else re-run: PARTIAL gives the light-class stacks, also useful as the contrast). Host za-mh-75.',
            env={'LARECOMP_SAMPLE': '55,45', 'LARECOMP_SAMPLE_EXEC': 'all', 'VH_PROFILE': None}))
