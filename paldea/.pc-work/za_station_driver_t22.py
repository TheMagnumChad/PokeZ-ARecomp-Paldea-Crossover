"""Driver run t22: the t17/t21 route (Yes to Gare, Save) on clerk-unpause-11 (category-object census). New wrapper so
za_station_driver_train_talk.py stays as it was. usage: za_station_driver_t22.py"""
import sys
import za_station_clerk_unpause_scope5 as scope5
sys.modules['za_station_clerk_unpause_scope4'] = scope5
import za_station_driver_train_talk as talk

talk.VARIANTS['t22'] = ('cl-drv-tp',) + talk.VARIANTS['t15'][1:]
for name in ('SCOPE4_BUILD', 'TEXT_OVERLAY', 'SCOPE_BUILD'):
    getattr(talk, name).add('t22')
talk.STOP['t22'] = talk.STOP['t21']

if __name__ == '__main__':
    talk.main('t22')
