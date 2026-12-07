"""VY: all-Paldea slot jobs for the restored visual classes (static; builders unchanged, wrapped in-process).
  crawl              VY_scene_diff's SV crawl with every tile kept -> D:/Games/Paldea/temp/vy/scene-diff-sv-all.json
  lights OUT         vy75 rule (VY_night_lights) over the all-Paldea cache  -> same part p1_vwrlt01 / bk0403
  waterfall OUT      vy77 rule (VY_waterfall_fx) over the all-Paldea cache  -> same part p1_vwrwf01 / bk0302
  count              counts per class from the all cache
Ruins: VY_TILES=all VY_plan_ruins.py --build OUT. Signposts: VY_TILES=all VY_signposts.py --build OUT.
Torches: VY_torches.py already covers all of Paldea (vy78 = the all-tiles build).
Each all-tiles layer REPLACES its route layer (same part + bk paths); mount one of the two.
"""
import json, sys
from pathlib import Path

D = Path('D:/Games/Paldea/temp/vy')
ROUTE_CACHE, ALL_CACHE = str(D / 'scene-diff-sv.json'), D / 'scene-diff-sv-all.json'


def redirect():
    real = Path.read_text
    Path.read_text = lambda self, *a, **k: real(ALL_CACHE if str(self).replace('\\', '/') == ROUTE_CACHE.replace('\\', '/') else self, *a, **k)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'crawl':
        import VY_scene_diff as SD
        SD.keep_route = lambda t: t != 'global'
        real_write = Path.write_text
        Path.write_text = lambda self, data, *a, **k: real_write(ALL_CACHE if self.name == 'scene-diff-sv.json' else self, data, *a, **k)
        SD.sv()
    elif mode == 'count':
        import collections
        rows = json.loads(ALL_CACHE.read_text())['rows']
        print(len(rows), 'roots;', 'lights', sum(r['types'].get('trinity_LightApplierComponent', 0) for r in rows),
              'waterfall roots', sum(1 for r in rows if any('field_waterfall' in i for i in r['info'])),
              'tiles', len({r['tile'] for r in rows}))
    elif mode in ('lights', 'waterfall'):
        redirect()
        import VY_bk_part as BP
        if mode == 'lights':
            import VY_night_lights as M
            files, rep = M.build()
            print(rep['lights'], 'lights'); print(BP.write(sys.argv[2], files, 'VY_all_jobs.py lights (VY_night_lights rule)', rep))
        else:
            import VY_waterfall_fx as M
            files, rep = M.build()
            print(len(rep), 'spray points'); print(BP.write(sys.argv[2], files, 'VY_all_jobs.py waterfall (VY_waterfall_fx rule)', rep))
