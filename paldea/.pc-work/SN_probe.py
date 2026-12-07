import sys
sys.path.insert(0,'.')
from W4_area_import import resolve
c=[]
for s in ('ui_map_icon_data','ui_map_icon_data_su1','ui_map_icon_data_su2','ui_map_icon_data_dlc1','ui_map_icon_data_dlc2','on_cursor_data_point','on_cursor_data_point_su1','on_cursor_data_point_su2','on_cursor_data_point_dlc1','on_cursor_data_point_dlc2'):
    c.append(f'world/data/ui/map_icon_data/{s}/{s}_array.bin')
for s in ('ymap_place_name_dlc1_data','ymap_place_name_dlc2_data','ymap_destination_dlc1_data'):
    c.append(f'world/data/ui/ymap/{s}/{s}_array.bin')
c+= [f'world/scene/parts/field/resident_event/resident_fly_landing_/resident_fly_landing_{n}.trscn' for n in ('0','su1','su2')]
c+= [f'message/dat/English/common/{n}.dat' for n in ('ymap_point_name','ymap_point_name_su1','ymap_point_name_su2','ymap_place_name')]
r=resolve(c,limit=128<<20)
for p,(o,b,ref) in r.items(): print(p.split('/')[-1], None if b is None else len(b), (ref or '')[:50])
