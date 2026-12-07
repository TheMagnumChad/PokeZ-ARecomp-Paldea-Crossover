"""XS_walk3 over the epilogue stage (xs-epilogue-01 replaces xs-finale-02 at the chain top).  python -B XS_walk4.py"""
import XS_starfall_flags as XF
import XS_walk3 as W

top = XF.PRIVATE / 'xs-epilogue-01/mods/ek5/romfs'
W.SOURCES['map'] = (top / XF.MAP_REL, lambda k: True)
W.SOURCES['trainer'] = (top / XF.TRAINER_REL, lambda k: True)

if __name__ == '__main__':
    got = W.have()
    assert ('CROSSOVER_PATH_STARFALL_DONE', 'TRUE') in got
    blocked = [r for r in XF.steps() if (r['marker_flag'], 'TRUE' if r['action'] == 'ACTIVE' else 'FALSE') not in got]
    print('first blocked:', f"{blocked[0]['event']} {blocked[0]['action']} {blocked[0]['marker_flag']}" if blocked
          else 'none: all Starfall marker steps written; STARFALL_DONE set on the farewell')
