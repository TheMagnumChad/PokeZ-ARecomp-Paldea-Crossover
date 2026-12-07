"""Driver runs on clerk-unpause-12 (category chain cut to CTG01 in Paldea): t23 = Yes to Gare + Save (t15 input),
t24 = No + Save (t16 input). New wrapper; za_station_driver_train_talk.py stays as it was.
usage: za_station_driver_t23.py t23|t24"""
import sys
import za_station_clerk_unpause_scope6 as scope6
sys.modules['za_station_clerk_unpause_scope4'] = scope6
import za_station_driver_train_talk as talk

talk.VARIANTS['t23'] = ('cl-drv-tq',) + talk.VARIANTS['t15'][1:]
talk.VARIANTS['t24'] = ('cl-drv-tr',) + talk.VARIANTS['t16'][1:]
# t25 (lead 2026-11-29 23:10Z): rerun of t23; in t23 the 4.5 s taxi cut stalled the walk and A never opened the talk
talk.VARIANTS['t25'] = ('cl-drv-ts',) + talk.VARIANTS['t15'][1:]
for v, like in (('t23', 't15'), ('t24', 't16'), ('t25', 't15')):
    for name in ('SCOPE4_BUILD', 'TEXT_OVERLAY', 'SCOPE_BUILD'):
        getattr(talk, name).add(v)
    if like in talk.WITH_SAVE_STEPS:
        talk.WITH_SAVE_STEPS.add(v)
    talk.STOP[v] = talk.STOP[like]

if __name__ == '__main__':
    talk.main(sys.argv[1])
