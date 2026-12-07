import sys,json
sys.path.insert(0,'.')
from W4_area_import import resolve
from W9_flat import Schema
from collections import Counter
P='world/data/ui/map_icon_data/ui_map_icon_data/ui_map_icon_data_array'
Q='world/data/ui/ymap/ymap_destination_dlc1_data/ymap_destination_dlc1_data_array'
r=resolve([P+'.bin',P+'.bfbs',Q+'.bin',Q+'.bfbs'],limit=128<<20)
g=lambda s:r[s][1]
t=Schema(g(P+'.bfbs')).decode(g(P+'.bin'))['values']
print(len(t)); print(Counter(x['mapIconKind'] for x in t))
print(Counter(x['followSceneName'] for x in t).most_common(8))
print(json.dumps(t[0],default=str)[:500])
d=Schema(g(Q+'.bfbs')).decode(g(Q+'.bin'))['values']
print(len(d)); print(json.dumps(d[0],default=str)[:400])
