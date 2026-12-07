"""XS round 3 static Starfall playthrough over the new layers: xs-bases-01 (all five Starmobile spawners placed;
barrage stand-in), xs-cass-01 boss rows, xs-finale-02 guarded map + finale trainer rows. Prints the first marker step
no reachable row writes.   python -B XS_walk3.py"""
import XS_starfall_flags as XF

P = XF.PRIVATE
SOURCES = {  # (file, rows reachable in the field)
    'boss': (P / 'xs-cass-01/romfs' / XF.BOSS_REL, lambda k: k.startswith('spn_pld_star_')),   # XS_bases + UT spawners
    'map': (P / 'xs-finale-02/mods/ek5/romfs' / XF.MAP_REL, lambda k: True),
    'trainer': (P / 'xs-finale-02/mods/ek5/romfs' / XF.TRAINER_REL, lambda k: True),
}


def have():
    import W6C_trigger as trigger
    out = set()
    for path, reach in SOURCES.values():
        for row in trigger.rows(path.read_bytes()):
            if reach((row['params'] or [''])[0]):
                out |= XF.writes([row])
    return out


if __name__ == '__main__':
    got = have()
    assert ('FSYS_YMAP_SCENARIO_DAN_HONOO', 'FALSE') in got
    for r in XF.steps():
        if (r['marker_flag'], 'TRUE' if r['action'] == 'ACTIVE' else 'FALSE') not in got:
            print('first blocked:', r['event'], r['action'], r['marker_flag'])
            break
    else:
        print('all Starfall marker steps written')
