"""Verify and compose a private unified Play profile from local production receipts."""

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from crossover_game_paths import file_hash


LAYERS = {
    'w12': (),
    'w16': ('w12',),
    'w17': ('w12',),
    'cw': ('w12', 'w17'),
    'w18': ('w12', 'w17'),
    'w20': (),
    'w19': (),
    'w4': (),
    'w4-dlc1': ('w4',),
    'w4-dlc2': ('w4',),
    'w5': ('w12', 'w16', 'w4'),
    'w5sv': ('w5',),
    'w13': ('w12', 'w4', 'w5'),
    'w6': ('w4',),
    'w6c': ('w12', 'w4'),
    'w7': ('w4',),
    'w9': ('w4', 'w5'),
    'w10': (),
    'w11': ('w4',),
    'bb': ('w4',),
    'launcher': (),
}
OPTIONAL = {'w4-dlc1', 'w4-dlc2', 'w5sv', 'w20', 'w6', 'w6c', 'cw'}
# Roles that may seal only runtime inputs (no RomFS mount).
INPUT_ONLY = {'w13', 'w5sv', 'cw'}
# Disabled stubs: a plan, host or layer that names one is refused. W22 has no data layer: its tables are compiled into
# the mh-08 merged host, whose receipt contract (HOST_ROUTES[MH08]) pins the W22 module.
DISABLED_LAYERS = {
    'w22': 'W22 passive abilities are disabled as a data layer: W22 has no data stage; its tables are '
           'compiled into the mh-08 merged host (rev 2 into mh-09), so pin that host instead.',
    'w17-habitat': 'The CW renderer and CT Habitat hooks require a future merged MH host. '
                   'LARECOMP_W17_HABITAT_OVERLAY and LARECOMP_W17_HABITAT_PROFILE remain off in production Play.',
}
HOOKS = {'driver', 'w5r-lottery', 'w5sv', 'w7s', 'w11-bc', 'bb-map-travel',
         'w17-dex', 'w6-trainers', 'launcher', 'w9t'}
HOST_RELEASE = 'mh-03'
MH07 = 'mh-07'
# SHA256(W9T_build.py bytes followed by W9T_tera.c bytes) for this release.
W9T_SOURCE_HASH = '0f9bedf003c04cbe195e9f06f105c90765f64d7d89b1a1df92a69a448d3f2b02'
# mh-05 hashes W9T_build2.py, W9T_tera2.c and W9T_build.py in that order.
# mh-06 and mh-07 hash W9T_build3.py, W9T_tera3.c, W9T_build2.py and W9T_build.py in that order.
W9T_SOURCE_HASHES = {
    'mh-03': W9T_SOURCE_HASH,
    'mh-05': 'ec4187685194838462443e556bc53c3606d7f0bdf86bd71faa059c40ddd30aa3',
    'mh-06': '4638e1efd8e22fa7e6a9a1d951eb49cfebf9a1760d9c23b46bf8fa37a3e21a6b',
}
W9T_SOURCE_HASHES['mh-07'] = W9T_SOURCE_HASHES['mh-06']
# Authored source files of each pinned mh-07 module, in the order MH_build.py concatenates them
# (MH_mh-07-manifest.json modules[*].sources_sha256).
MH07_MODULE_SOURCES = {
    'w9t': (
        ('W9T_build3.py', 'c1ab02b54698848000f14488560bc541cfbd7ac82b28923e610724b9889af48e'),
        ('W9T_tera3.c', '0d7a1f9f8f7802f1ff9477046cff0c180d232faae68e06dd16729ccde1599ad9'),
        ('W9T_build2.py', '98d78ab21fb1e0ac0c2e6b14010febed877b61986005d83878baaf889de34963'),
        ('W9T_build.py', 'f9fef185c387a2a8126c784d95cf53b51e9dc6443fc67a6922a4f3364b79217b'),
    ),
    'w20h': (
        ('W20H_build.py', 'cbce8df21c6d636b4a0b5fd807a4ae7bd6811dc2a1cc577db0cb00b066126219'),
        ('W20H_moves.c', 'f6e6b1ed4d0cf5055973f22be6b7249f38980c0870afde6eea5013da12284290'),
    ),
    'w5sv': (
        ('W5SV_v4_build.py', '0bc8b89b92371076226475a532b8b5aa199aeae0f5759a313e622ddb0ee033bb'),
        ('W5SV_v4_spawner.c', 'c42ec1db582f5e28707d3d3088195b14e1b24cd728c29d565290abeac3358152'),
        ('W5SV_v3_build.py', 'ddeed25cbfbda2e2314c3a2d5b59a5af98693880929c02f21f62784bb10cfd5d'),
        ('W5SV_v2_build.py', 'f1ad5a0ef322a0ba3fbd0c4375b6bb2094fa4fbfb9cc30a40748fdd84fdc0802'),
        ('W5SV_build.py', 'e8006a8098938ad0fd79e9146ddcbe88e7fa72f036bc765e24c44264438f905c'),
    ),
    'w11-bc': (
        ('BC3_build.py', 'a7a3dd83af2b39f02f2e53cfd66901b952c01b88278867ed2389ee84a9c04eb2'),
        ('BC3_area_fs.c', '5e700fad6bd62fd83a31c53c67533942e92cc8db1f0577072e47a79ff739e51b'),
        ('BC3_assets.py', '1002bf20018089d559f9f929d1c32b767335454494f6c0209f7f5fec701e89ce'),
        ('BC_build.py', 'bf113bd187178ad043fecfa50533b64fa6065155b4a144e19348da936e678e3b'),
        ('BC_world.c', '5e3b8219228cd14a2548c946c6df69d5287ddfd8eae8c2bd1111d4efa9f9ae80'),
        ('BC_hooks.c', 'e62c1587f4f274d5046b6dd2795e28c08cb00b363a996db63236950836155369'),
        ('AF_native_hooks.c', '1eb2a8f46a8eab0d7d7db39c0fb3961acc39cb302e4db72bee97584880c2402b'),
        ('AF_daynight.c', '6d3ccb3dae4fc6930ea57929e5441d329111bf85a060e2e5c409ce45d349da86'),
        ('AF_daynight.h', 'ea1905e7582c6dd4483f11d3940194d6f68e5d22046d0e2490b295ebd7015d98'),
    ),
}
# SHA-256 of the concatenated authored files above, in the same order.
MH07_SOURCE_HASHES = {
    'w9t': W9T_SOURCE_HASHES['mh-07'],
    'w20h': '5438ed289d541f3fbe02bdd1d5ee27cf36572dc071d2a545179fdb8a4169a7b5',
    'w5sv': '5641b918d3d6f77924ca72b0d35a7d729a6e0e3d3afdfb8d2a10c9ae2faa8ba8',
    'w11-bc': 'b107948e50475e233c6501718416da063062428e90811abe4a525dbb34ba7186',
}
W20H_ENTRIES = ('0x2d2fc0', '0x859f00', '0x5ddd48')
# W9T stage 3: 22 exclusive entries (MH_mh-07-manifest.json modules[w9t].hooks).
W9T3_ENTRIES = ('0x6a550', '0x6a740', '0x99c84', '0xa4354', '0x235c2c', '0x2d4fc4', '0x2e5c40', '0x2eac60',
                '0x30d560', '0x3aa354', '0x3aa940', '0x3aac64', '0x3ab6f0', '0x3f919c', '0x858d94', '0x934838',
                '0x9d3dc0', '0xc5c398', '0xcb6728', '0xda1aa8', '0x288efa8', '0x288f00c')
MH07_HOOK_ENTRIES = {'w9t': W9T3_ENTRIES, 'w20h': W20H_ENTRIES}
# mh-08 (MH_mh-08-manifest.json): mh-07 with W9T stage 4 (Tera-type lock, Stellar, battle-exit serial) in place of
# stage 3, the W22 passive-ability module, and W20H stage 2 in place of stage 1. W5SV v4 and BC3 are unchanged.
MH08 = 'mh-08'
MH08_MODULE_SOURCES = {
    'w9t': (
        ('W9T_build4.py', 'f83d694815e5b161459e104881aaee00807fafc5087a423498df18b12a3576e0'),
        ('W9T_tera4.c', '0aa36c36b807a3d7654b97edffd4896b8e6e819a2d947223de06bf3c50adab2c'),
        MH07_MODULE_SOURCES['w9t'][0],                              # W9T_build3.py (stage-3 pins; not W9T_tera3.c)
        *MH07_MODULE_SOURCES['w9t'][2:],                            # W9T_build2.py, W9T_build.py
    ),
    'w20h': (
        ('W20H_build2.py', '8d58530c66553fda8391e2948a930620be53fdafcda68d89e44122928ffdd68b'),
        ('W20H_moves2.c', 'ae83393f2cc7c583840dcb3d3603db8bd6008ac3f7ffe93183d0f6c435285675'),
        MH07_MODULE_SOURCES['w20h'][0],                             # W20H_build.py (stage-1 stock pins)
    ),
    'w22': (
        ('W22_build.py', '90ec2a728d2a8ceaaed8c2c8cd52ba651106e02601ad3f119ceabbff94a0f4bc'),
        ('W22_passives.c', 'e6901d7776ba484b05ade3cd37759d4c19f359ba8e044fe4eb8c968e54982d8e'),
        ('W22_ledger.json', '716b5512677378eeca5f8a00657459fcdfe1ad072006552cac59d5056945ae7f'),
    ),
    'w5sv': MH07_MODULE_SOURCES['w5sv'],
    'w11-bc': MH07_MODULE_SOURCES['w11-bc'],
}
MH08_SOURCE_HASHES = {
    'w9t': 'f6f599a460bcd2c7ffbd6fcc7399c156080ca5d60d1ba37bc80b5d3d36e7df03',
    'w20h': 'eee6c2556c014191f22597567774e9f75fe2222bed2b68b8cabb617bf3e32b57',
    'w22': 'c6cc69fb832e21f2e23c03ed2645a2cb41119f4a4c0f8f5d404435e16ec4692b',
    'w5sv': MH07_SOURCE_HASHES['w5sv'],
    'w11-bc': MH07_SOURCE_HASHES['w11-bc'],
}
# W22: six exclusive entries (resolver stat reads, staged Speed, effectiveness, PK form getter, fighter release).
W22_ENTRIES = ('0x288e5fc', '0x288e6c8', '0x288ec04', '0x2d4944', '0xe4d190', '0xd75c08')
MH08_HOOK_ENTRIES = {'w9t': W9T3_ENTRIES, 'w20h': W20H_ENTRIES, 'w22': W22_ENTRIES}
# Module switches an mh-08 receipt must restate (MH manifest module_switches). The composer never sets them.
MH08_SWITCHES = {'w9t': ('LARECOMP_W9T_TERA',), 'w20h': ('LARECOMP_W20H_MOVES',), 'w22': ('LARECOMP_W22_PASSIVES',)}
# mh-09 (MH_mh-09-manifest.json): mh-08 with W22 rev 2 (held Booster Energy, W9T battle-exit scope) and W20H stage 3
# (battle weather/terrain writer: three more exclusive entries). W9T stage 4, W5SV v4 and BC3 are unchanged.
MH09 = 'mh-09'
MH09_MODULE_SOURCES = {
    'w9t': MH08_MODULE_SOURCES['w9t'],
    'w20h': (
        ('W20H_build3.py', '94ead45d8f4fe678dcb7b8cc492d156283124eeb0bc188ea2b3019be3bc8af34'),
        ('W20H_moves3.c', 'ff6dd009b6dbd1ee2f93cee0afbe471d8548f80ab66644f68fba812c34ad6a5d'),
        *MH08_MODULE_SOURCES['w20h'][::2],                          # W20H_build2.py, W20H_build.py (not W20H_moves2.c)
    ),
    'w22': (
        ('W22_build2.py', '8e4edf978b4c41339a8e5b603e0d1a52ccaa49cd016bfab5ee300ca1de07fba5'),
        ('W22_passives2.c', 'fa5e073c183cca02b8768f376560920421ea7209d673b87befbc0df01688583c'),
        MH08_MODULE_SOURCES['w22'][0],                              # W22_build.py (rev-1 pins, ledger, tables)
        MH08_MODULE_SOURCES['w22'][2],                              # W22_ledger.json (not W22_passives.c)
    ),
    'w5sv': MH08_MODULE_SOURCES['w5sv'],
    'w11-bc': MH08_MODULE_SOURCES['w11-bc'],
}
MH09_SOURCE_HASHES = {
    'w9t': MH08_SOURCE_HASHES['w9t'],
    'w20h': 'e25a29a6a6d2b7146256c41ea7812f1ab28380a3211a0211342df32e281439fe',
    'w22': 'c59ce79ce2434fcea5e2212601d942f5b9ca7d92f46c9036e84860c133d3b708',
    'w5sv': MH08_SOURCE_HASHES['w5sv'],
    'w11-bc': MH08_SOURCE_HASHES['w11-bc'],
}
# W20H stage 3: stage 1/2's three entries plus move execution 0x857870, phase-94 rate 0x23309c, field weather 0x31867c.
W20H3_ENTRIES = (*W20H_ENTRIES, '0x857870', '0x23309c', '0x31867c')
MH09_HOOK_ENTRIES = {'w9t': W9T3_ENTRIES, 'w20h': W20H3_ENTRIES, 'w22': W22_ENTRIES}
# mh-10 (MH_mh-10-manifest.json): mh-09 with W9T stage 5 (on-field form refresh: safe point 0x12ee60, observed
# 0x3aaf00) in place of stage 4 and W22 rev 3 (its model refresh requests) in place of rev 2. W20H stage 3, W5SV v4
# and BC3 are unchanged.
MH10 = 'mh-10'
MH10_MODULE_SOURCES = {
    'w9t': (
        ('W9T_build5.py', 'd726f74c5aee49d71cbcc4194ec56cc9b5608ed678081d8530590cf13028cf91'),
        ('W9T_tera5.c', '6bd5cc83e164a5fb6b8e67c874bab49fda4bae03d4e05bbb56e9f180d96284fa'),
        *MH08_MODULE_SOURCES['w9t'],                                # W9T_build4.py, W9T_tera4.c, stage 3/2/1 builders
    ),
    'w20h': MH09_MODULE_SOURCES['w20h'],
    'w22': (
        ('W22_build3.py', 'e31ed0bcf74e2f478df5dee14e714a163fb556d24b1d95d5fe8a76015daf2038'),
        ('W22_passives3.c', '883d18db7eb6e7cf9ab3f34742158d3d06c8890b3246c70db11d544946be8f79'),
        *MH09_MODULE_SOURCES['w22'],                                # W22_build2.py, W22_passives2.c, W22_build.py, ledger
    ),
    'w5sv': MH09_MODULE_SOURCES['w5sv'],
    'w11-bc': MH09_MODULE_SOURCES['w11-bc'],
}
MH10_SOURCE_HASHES = {
    'w9t': '6c8fdb51528783eaa8de33278d97a77165b28140dac37d9e13c7d551853e3bc5',
    'w20h': MH09_SOURCE_HASHES['w20h'],
    'w22': '6f94fa36c7f361e054464ada6fe34d17afab4115eeacfc48bd619fe362cf8440',
    'w5sv': MH09_SOURCE_HASHES['w5sv'],
    'w11-bc': MH09_SOURCE_HASHES['w11-bc'],
}
# W9T stage 5: stage 3/4's 22 entries plus the form-refresh safe point 0x12ee60 and the observed submit 0x3aaf00.
W9T5_ENTRIES = (*W9T3_ENTRIES, '0x3aaf00', '0x12ee60')
MH10_HOOK_ENTRIES = {'w9t': W9T5_ENTRIES, 'w20h': W20H3_ENTRIES, 'w22': W22_ENTRIES}
# mh-11 (MH_mh-11-manifest.json): mh-10 with W9T stage 6 (Tera visual groundwork, no new entry) in place of stage 5,
# plus the observe-only trace module w9t6t (W9T_trace6.c, switch LARECOMP_W9T6_TRACE, writes=0) merged right after
# w9t. w9t6t has no BH hook key of its own: its files, its 18 exclusive entries and its switch are restated in the
# receipt's module_sources, hook_entries and module_switches. W22 rev 3, W20H stage 3, W5SV v4 and BC3 are unchanged.
MH11 = 'mh-11'
MH11_MODULE_SOURCES = {
    'w9t': (
        ('W9T_build6.py', '8007b5a560d515f8236468c27b325fb4d77fbc30c5beb8d58a1c2a1757a38404'),
        ('W9T_tera6.c', '01fe9a92ada0e488c6c68f1c83ebcaf925cff4e6b9da65a36854490ae32779aa'),
        *MH10_MODULE_SOURCES['w9t'],                                # W9T_build5.py, W9T_tera5.c, stage 4/3/2/1 files
    ),
    'w9t6t': (
        ('W9T_trace6_build.py', 'd06583c3e73a6f25df671931a0e31738d805c0790e337d246163edb5c220e2a5'),
        ('W9T_trace6.c', '2a9683ca6494b25dd4087a3c329354db5e3f48f63da51f257381c89474ae77c7'),
    ),
    'w22': MH10_MODULE_SOURCES['w22'],
    'w20h': MH10_MODULE_SOURCES['w20h'],
    'w5sv': MH10_MODULE_SOURCES['w5sv'],
    'w11-bc': MH10_MODULE_SOURCES['w11-bc'],
}
MH11_SOURCE_HASHES = {
    'w9t': 'd8e4f6626457e228f2dec879a7572c51eb086ef84b40121f64922a0c8d701102',
    'w20h': MH10_SOURCE_HASHES['w20h'],
    'w22': MH10_SOURCE_HASHES['w22'],
    'w5sv': MH10_SOURCE_HASHES['w5sv'],
    'w11-bc': MH10_SOURCE_HASHES['w11-bc'],
}
# SHA256(W9T_trace6_build.py + W9T_trace6.c): not a hook pin (w9t6t has no BH hook key); checked through the files.
MH11_W9T6T_SOURCE_HASH = '73c7d9c03269ee899f01f1adfb21e6bf621211b39cca3680dfb9460a9fc1ae73'
# w9t6t: sequence gates, cut-in/presentation, demo paths, model join, form-change load/swap/finish, aura reads.
W9T6T_ENTRIES = ('0xaea40', '0x101df8', '0x101ec4', '0x1023f8', '0x1fafe0', '0x29eefc', '0x2ea4b8', '0x2ea5b8',
                 '0x33e510', '0x3ab2f0', '0x3abaf8', '0x6d8e7c', '0x7804d0', '0x95b578', '0xb12e10', '0xbdbbc0',
                 '0x183ca88', '0x2962298')
MH11_HOOK_ENTRIES = {'w9t': W9T5_ENTRIES, 'w9t6t': W9T6T_ENTRIES, 'w20h': W20H3_ENTRIES, 'w22': W22_ENTRIES}
MH11_SWITCHES = {**MH08_SWITCHES, 'w9t6t': ('LARECOMP_W9T6_TRACE',)}
# Each accepted merged host: its hook key set and the hooks pinned to authored sources. mh-07 and mh-08 receipts also
# restate the per-file source pins and the exclusive hook entries; mh-08 receipts also restate the module switches.
HOST_ROUTES = {
    HOST_RELEASE: {'hooks': frozenset(HOOKS), 'pins': {'w9t': W9T_SOURCE_HASH}, 'sources': None, 'entries': None,
                   'switches': None},
    MH07: {'hooks': frozenset(HOOKS | {'w20h'}), 'pins': MH07_SOURCE_HASHES,
           'sources': MH07_MODULE_SOURCES, 'entries': MH07_HOOK_ENTRIES, 'switches': None},
    MH08: {'hooks': frozenset(HOOKS | {'w20h', 'w22'}), 'pins': MH08_SOURCE_HASHES,
           'sources': MH08_MODULE_SOURCES, 'entries': MH08_HOOK_ENTRIES, 'switches': MH08_SWITCHES},
    MH09: {'hooks': frozenset(HOOKS | {'w20h', 'w22'}), 'pins': MH09_SOURCE_HASHES,
           'sources': MH09_MODULE_SOURCES, 'entries': MH09_HOOK_ENTRIES, 'switches': MH08_SWITCHES},
    MH10: {'hooks': frozenset(HOOKS | {'w20h', 'w22'}), 'pins': MH10_SOURCE_HASHES,
           'sources': MH10_MODULE_SOURCES, 'entries': MH10_HOOK_ENTRIES, 'switches': MH08_SWITCHES},
    MH11: {'hooks': frozenset(HOOKS | {'w20h', 'w22'}), 'pins': MH11_SOURCE_HASHES,
           'sources': MH11_MODULE_SOURCES, 'entries': MH11_HOOK_ENTRIES, 'switches': MH11_SWITCHES},
}
# Hosts that carry the mh-07 data readers (W5SV v4 table, W20H, BC3 area binding).
MH07_HOSTS = (MH07, MH08, MH09, MH10, MH11)
# Hosts that carry the W20H stage-3 field writer that the moves-03c field moves need.
MH09_HOSTS = (MH09, MH10, MH11)
HOST_HOOK_PINS = {name: route['pins'] for name, route in HOST_ROUTES.items()}
W12_MOD = 'w12-sv-pokemon'
W12_RELEASE = f'{W12_MOD}-02'
W12_RELEASE_03 = f'{W12_MOD}-03'
W12_REFERENCE_MANIFEST = '27f5822ac737a82d9baa3aeef8ef02788547f8d741e6b768ad279b2cddcdb116'
W19_MOD = 'w19-sv-items'
SYSTEM_FLAG = 'ik_event/bin/flag/system_flag.bin'
ITEM_TABLE = 'romfs/world/exl/item_data/item_data/item_data.bin'
MOVE_TABLE = 'romfs/avalon/data/waza_array.bin'
PERSONAL_TABLE = 'romfs/avalon/data/personal_array.bin'
W5SV_TABLES = {'stock': 'paldea-0501-stock.bin', 'compass': 'paldea-0501-compass-rules.bin'}
W5SV_MANIFEST = 'W5SV_tables.json'
W5SV_TABLE_ENV = 'LARECOMP_W5SV_TABLE'
BC3_MANIFEST = 'BC3_inputs.json'
BC3_PROFILE = 'light/env/env_bc_wrld3/env_bc_wrld3.trlgt'
AREA_REGISTRY = 'romfs/world/ik_data/field/area/field_scene_area/field_scene_area_array.bin'
OVERLAY_MANIFEST = 'overlay-manifest.json'
W19_MANIFEST = 'manifest.json'
W17_MANIFEST = 'manifest.json'
W17_MAP = 'map-distribution.json'
CW_RELEASE = 'w17-03b'
CW_STAGE = 'w17-sv-pokedex-03b-seal-01'
CW_REGIONS = ('paldea', 'kitakami', 'blueberry')
RELEASES = {
    'cw': (CW_RELEASE,),
    'w12': (W12_RELEASE, W12_RELEASE_03),
    'w16': ('overlay-v2', 'overlay-v5-compass'),
    'w19': ('items-01', 'items-02'),
    'w20': ('moves-01', 'moves-02', 'moves-03b', 'moves-03c'),
    'w5sv': ('w5sv-04',),
    'w4': ('p1_wrld', 'p1_wrlv'),
    'w4-dlc1': ('p1_dlc1', 'p1_dlv1'),
    'w4-dlc2': ('p1_dlc2', 'p1_dlv2'),
    'w13': ('fixed-gifts-01',),
    'w6c': ('w6c-paldea-trainers',),
    'w10': ('academy-uniform-05', 'academy-uniform-06'),
}
MOUNT_NAMES = {'w12': W12_MOD, 'w16': 'w16-overworld-behavior', 'w6c': 'w6c-paldea-trainers'}
RELEASE_MOUNTS = {'w17-02': ('w17', 'w17-sv-pokedex'), 'w17-03': ('w17', 'w17-sv-pokedex'),
                  'w18-custom': ('w18', 'w18-custom'),
                  'moves-01': ('w20', 'bo20'), 'moves-02': ('w20', 'bs20'), 'moves-03b': ('w20', 'w20m3b'),
                  'moves-03c': ('w20', 'w20m3c'),
                  'bc3': ('w11', 'w11-bc3-lighting')}
RELEASE_OWNER = {version: role for role, versions in RELEASES.items() for version in versions}
RELEASE_OWNER.update({version: owner for version, (owner, _) in RELEASE_MOUNTS.items()})
# Cumulative move releases and their generator manifest kinds.
MOVE_RELEASES = {'moves-02': 'w20-moves-02', 'moves-03b': 'w20-moves-03b', 'moves-03c': 'w20-moves-03c'}
# Data releases whose host code exists only in mh-07 (W5SV v4 table reader, W20H, BC3 area binding).
MH07_RELEASES = {('w5sv', 'w5sv-04'), ('w20', 'moves-03b'), ('w11', 'bc3')}
# Data releases whose host code exists only in mh-09: moves-03c's eight field moves need the W20H stage-3 writer.
MH09_RELEASES = {('w20', 'moves-03c')}
# Releases built from the W13 Compass layer; they need the Compass profile.
COMPASS_RELEASES = {('w16', 'overlay-v5-compass')}


def check_release(role, version, mod):
    if role in RELEASES and version not in RELEASES[role]:
        raise ValueError(f'Unsupported unified Play release for {role}: {version}.')
    required_mount = MOUNT_NAMES.get(role)
    if version in RELEASE_MOUNTS:
        required_mount = RELEASE_MOUNTS[version][1]
    if required_mount and mod != required_mount:
        raise ValueError(f'Unified Play requires {version} mounted as {required_mount}.')
    if RELEASE_OWNER.get(version, role) != role or (mod in RELEASE_OWNER and mod != version):
        raise ValueError(f'Conflicting unified Play release for {role}: {version} mounted as {mod}.')
    if any(v and v.startswith('academy-uniform-') and (role != 'w10' or v != version) for v in (mod, version)):
        raise ValueError(f'Conflicting unified Play uniform: {mod}.')
    if any(name in (mod, version) and owner != role for owner, name in MOUNT_NAMES.items()):
        raise ValueError(f'Conflicting unified Play mount for {role}: {mod}.')
    if any(name in (mod, version) and owner != role for owner, name in RELEASE_MOUNTS.values()):
        raise ValueError(f'Conflicting unified Play mount for {role}: {mod}.')
    if W19_MOD in (mod, version) and (role, version, mod) != ('w19', 'items-02', W19_MOD):
        raise ValueError(f'Unified Play reserves {W19_MOD} for W19 items-02.')


def checked(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f'Unified Play path points outside its staged location: {path}')
    return path


def token(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z0-9][a-z0-9_.-]{0,63}', value) and not value.endswith('.')


def production(value):
    return (token(value) and value != 'spring-control'
            and not re.search(r'(?:^|[-_.])(?:qa|probe|test|fixture)\d*(?:$|[-_.])', value))


def hashes(value):
    return isinstance(value, dict) and all(isinstance(sha, str) and re.fullmatch(r'[0-9a-f]{64}', sha)
                                           for sha in value.values())


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('A unified Play receipt contains a duplicate JSON key.')
    return result


def read_json(path, pin=None):
    path = checked(path)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if pin is not None and digest != pin:
        raise ValueError(f'Unified Play receipt hash changed: {path}')
    return json.loads(raw, object_pairs_hook=unique_object)


def read_record(path, pin=None):
    data = read_json(path, pin)
    if not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 1:
        raise ValueError(f'Expected a version 1 unified Play record: {path}')
    return data


def source_identity(za, sv):
    # AY validates these prepared layouts before composition. Include the selected paths and pack stamps.
    archives = (za.romfs,) if za.romfs.is_file() else tuple(za.romfs / 'arc' / name
                                                         for name in ('data.trpfd', 'data.trpfs'))
    packs = {}
    for path in (*archives, za.dlc):
        stamp = path.stat()
        packs[str(path.relative_to(za.root))] = [stamp.st_size, stamp.st_mtime_ns]
    image = (sv.romfs / 'romfs.bin').stat()
    if (image.st_size, image.st_mtime_ns) != (sv.image_size, sv.image_mtime_ns):
        raise ValueError('The selected SV RomFS changed after validation. Start Play again.')
    identity = sv.identity()
    if identity.get('edition') not in ('scarlet', 'violet'):
        raise ValueError('Unified Play needs a validated Scarlet or Violet source edition.')
    return {'za': {'version': '2.0.2', 'root': str(za.root), 'exefs_hashes': za.exefs_hashes, 'packs': packs},
            'sv': {'version': '4.0.0', **identity}}


def inventory(root):
    """Return the actual files so a receipt cannot hide an extra runtime provider."""
    yield from _inventory(checked(root), {})


def _inventory(root, stats):
    """(XW) inventory() with one folder read per folder: a link or junction anywhere below is refused, as checked()
    did per path; stats gets each file's folder-read stat (size, mtime) for the hash cache."""
    with os.scandir(root) as entries:
        for entry in entries:
            path = root / entry.name
            st = entry.stat(follow_symlinks=False)
            if entry.is_symlink() or getattr(st, 'st_file_attributes', 0) & 0x400:  # (FILE_ATTRIBUTE_REPARSE_POINT)
                raise ValueError(f'Unified Play path points outside its staged location: {path}')
            if entry.is_dir(follow_symlinks=False):
                yield from _inventory(path, stats)
            elif entry.is_file(follow_symlinks=False):
                stats[path] = st
                yield path
            else:
                raise ValueError(f'Unexpected file type in unified Play: {path}')


_HASHES = {}  # (XW) str(path) -> [size, mtime_ns, created_ns, sha256] of a hashed file


def _cached_hash(path, st):
    row = _HASHES.get(str(path))
    stamp = None if st is None else [st.st_size, st.st_mtime_ns, getattr(st, 'st_birthtime_ns', st.st_ctime_ns)]
    if stamp is not None and row and row[:3] == stamp:
        return row[3]
    digest = file_hash(path)
    if stamp is not None:
        _HASHES[str(path)] = [*stamp, digest]
    return digest


def verify_files(root, expected, *, exclude=()):
    if not hashes(expected) or (not expected and root.exists()):
        raise ValueError(f'Invalid file inventory for unified Play: {root}')
    if not expected:
        checked(root)
        return
    stats = {}
    found = {path.relative_to(root).as_posix(): path for path in _inventory(checked(root), stats)}
    for name in exclude:
        found.pop(name, None)
    if found.keys() != expected.keys():
        name = min(found.keys() ^ expected.keys())
        raise ValueError(f'Unified Play file inventory differs at {root / name}')
    for name, digest in expected.items():
        if _cached_hash(found[name], stats.get(found[name])) != digest:
            raise ValueError(f'Unified Play file hash changed: {found[name]}')


def claim_romfs(files, role, owners, directories):
    for name in files:
        if name == 'mod.json':
            continue
        if not name.startswith('romfs/'):
            raise ValueError(f'Unified Play layer {role} has a file outside RomFS: {name}')
        parts = name.casefold().split('/')[1:]
        path = '/'.join(parts)
        if path in directories:
            raise ValueError(f'File and directory conflict for {name} in unified Play.')
        for key in (path, None) if parts[-1] == 'system_flag.bin' else (path,):
            if key in owners:
                raise ValueError(f'Conflicting providers for {name}: {owners[key]} and {role}.')
            owners[key] = role
        for end in range(1, len(parts)):
            directory = '/'.join(parts[:end])
            if directory in owners:
                raise ValueError(f'File and directory conflict for {name} in unified Play.')
            directories.add(directory)


def verify_message_pairs(owners):
    for path, owner in owners.items():
        if path and path.startswith('ik_message/dat/') and path.endswith(('.dat', '.tbl')):
            partner = path[:-4] + ('.tbl' if path.endswith('.dat') else '.dat')
            if owners.get(partner) != owner:
                raise ValueError(f'Unified Play needs one provider for both message files: {path} and {partner}.')


def input_manifest(root, side, name):
    if name not in side:
        raise ValueError(f'Unified Play needs a sealed {name} in {root}.')
    data = read_json(root / name, side[name])
    if not isinstance(data, dict):
        raise ValueError(f'Invalid unified Play input manifest in {root}.')
    return data


def romfs_key(name):
    return '/'.join(name.casefold().split('/')[1:])


def listed_files(entries, prefix):
    """Map a generator manifest's relative_file rows under prefix to their digests."""
    if (not isinstance(entries, list) or not all(isinstance(row, dict) and isinstance(row.get('relative_file'), str)
                                                 for row in entries)):
        return None
    listed = {row['relative_file']: row.get('sha256') for row in entries}
    if len(listed) != len(entries) or not all(name.startswith(prefix) for name in listed):
        return None
    return {name[len(prefix):]: digest for name, digest in listed.items()}


def verify_compass_block(manifest, compass, edition, label):
    block = manifest.get('compass')
    if compass:
        if not isinstance(block, dict) or block.get('edition') != edition or block.get('partial') is not False:
            raise ValueError(f'Unified Play {label} was not built for the Compass profile.')
    elif block is not None:
        raise ValueError(f'Unified Play {label} was built for Compass, but the stock profile is selected.')


def verify_moves(manifest, files, edition, version='moves-02', *, compass=False, owners=None):
    moves, mount = manifest.get('moves'), RELEASE_MOUNTS[version][1]
    rows_ok = (isinstance(moves, list) and all(isinstance(row, dict) and type(row.get('move')) is int for row in moves)
               and len({row['move'] for row in moves}) == len(moves))
    if version == 'moves-02':
        rows_ok = rows_ok and len(moves) == 123
    else:
        counts = manifest.get('counts')
        rows_ok = (rows_ok and isinstance(counts, dict) and counts.get('enabled') == 123
                   and isinstance(manifest.get('w20h'), dict))
    if (manifest.get('kind') != MOVE_RELEASES[version] or manifest.get('source_edition') != edition
            or manifest.get('reference_only') is not False or not rows_ok or MOVE_TABLE not in files):
        raise ValueError(f'Unified Play {version} needs the selected edition and the cumulative 123-move release.')
    if version != 'moves-02':
        verify_compass_block(manifest, compass, edition, version)
    expected = {name: digest for name, digest in files.items() if name != 'mod.json'}
    listed = listed_files(manifest.get('files'), f'mods/{mount}/')
    if listed is not None and version != 'moves-02':
        # moves-03b/03c may lift their personal composition and message banks into the earlier final provider.
        for name in listed.keys() - expected.keys():
            key = romfs_key(name)
            if ((name != PERSONAL_TABLE and not key.startswith('ik_message/dat/'))
                    or (owners or {}).get(key) in (None, 'w20')):
                listed = None
                break
            del listed[name]
    if listed != expected:
        raise ValueError(f'Unified Play {version} files differ from the move generator manifest.')


def verify_listed_overlay(manifest, files, mount, label):
    if (manifest.get('kind') != 'w16_overworld_behavior_overlay' or manifest.get('mod') != mount
            or listed_files(manifest.get('files'), f'mods/{mount}/')
            != {name: digest for name, digest in files.items() if name != 'mod.json'}):
        raise ValueError(f'Unified Play {label} files differ from the W16 generator manifest.')


def verify_lighting(manifest, files, owners):
    light = manifest.get('light')
    if (manifest.get('kind') != 'w11_bc3_streamed_world' or not isinstance(light, dict)
            or light.get('selector') != 'env_bc_wrld3' or light.get('path') != BC3_PROFILE
            or 'romfs/' + BC3_PROFILE not in files or files['romfs/' + BC3_PROFILE] != light.get('bc3_light_sha256')):
        raise ValueError('Unified Play BC3 needs the sealed env_bc_wrld3 lighting profile.')
    if owners.get(romfs_key(AREA_REGISTRY)) != 'w4':
        raise ValueError('Unified Play BC3 needs the W4 area registry that selects env_bc_wrld3.')


def verify_dex_03(manifest, side, files, sv_identity, compass):
    expected = {name: digest for name, digest in files.items() if name != 'mod.json'}
    listed = manifest.get('files')
    if (manifest.get('name') != 'w17-sv-pokedex-03' or manifest.get('edition') != sv_identity['edition']
            or manifest.get('sv_identity') != sv_identity
            or manifest.get('profile') != ('compass' if compass else 'stock')
            or not hashes(listed) or {f'romfs/{name}': digest for name, digest in listed.items()} != expected
            or side.get(W17_MAP) != manifest.get('map_sha256')):
        raise ValueError('Unified Play needs a W17 -03 habitat manifest for the selected SV inputs and profile.')


def verify_cw(manifest, side, sv_identity, profile, ct_inputs):
    if W17_MAP not in ct_inputs:
        raise ValueError('Unified Play CW requires sealed W12 and W17 -03 habitat inputs.')
    profiles = manifest.get('profiles')
    selected = profiles.get(profile) if isinstance(profiles, dict) else None
    if (manifest.get('stage') != CW_STAGE or manifest.get('edition') != sv_identity['edition']
            or manifest.get('sv_identity') != sv_identity or not isinstance(selected, dict)
            or selected.get('ct_manifest_sha256') != ct_inputs[W17_MANIFEST]
            or selected.get('ct_masks_sha256') != ct_inputs[W17_MAP]):
        raise ValueError(f'Unified Play CW needs the selected SV inputs and sealed {profile} W17 -03 profile.')
    expected = {f'maps/{region}.bc1' for region in CW_REGIONS}
    expected.update(f'{kind}/{region}.cwh' for kind in ('stock', 'compass') for region in CW_REGIONS)
    files = manifest.get('files')
    if (not isinstance(files, dict) or files.keys() != expected or side.keys() != expected | {W17_MANIFEST}
            or any(not isinstance(row, dict) or row.get('sha256') != side[name] for name, row in files.items())):
        raise ValueError('Unified Play CW payload differs from its sealed habitat manifest.')


def verify_w5sv(manifest, side, profile, carrier_inputs):
    tables = manifest.get('tables')
    if (manifest.get('kind') != 'w5sv_v4_runtime_tables' or manifest.get('format') != 'W5SVTAB4'
            or not isinstance(tables, dict)):
        raise ValueError('Unified Play W5SV needs the sealed v4 runtime table manifest.')
    for name, digest in side.items():
        row = tables.get(name)
        if name != W5SV_MANIFEST and (name not in W5SV_TABLES.values() or not isinstance(row, dict)
                                      or row.get('sha256') != digest):
            raise ValueError(f'Unified Play W5SV table differs from its manifest: {name}.')
    name = W5SV_TABLES[profile]
    if name not in side:
        raise ValueError(f'Unified Play W5SV needs the {profile} table {name}.')
    binding = tables[name].get('binding')
    if not isinstance(binding, dict) or binding.get('w5r_manifest_sha256') not in carrier_inputs.values():
        raise ValueError('Unified Play W5SV table is bound to a different W5 carrier layer.')
    return name


def compass_profile(edition, compass):
    """The launcher's Compass toggle: on by default for Violet, off for Scarlet."""
    if compass is None:
        return edition == 'violet'
    if type(compass) is not bool:
        raise ValueError('Set compass_profile to true or false.')
    if compass and edition != 'violet':
        raise ValueError('Compass 2.1.1.1 is a Violet mod. Select the stock profile for Scarlet.')
    return compass


def verify_host(name, host, prior):
    route = HOST_ROUTES[name]
    for field in ('hooks', 'module_sources', 'hook_entries', 'module_switches'):
        modules = host.get(field)
        if isinstance(modules, dict) and 'w17-habitat' in modules:
            raise ValueError(DISABLED_LAYERS['w17-habitat'])
    hooks, files = host.get('hooks'), host.get('files')
    if (host.get('kind') != 'bh-merged-host' or host.get('channel') != 'production'
            or host.get('version') != name or not hashes(hooks) or set(hooks) != route['hooks']
            or any(hooks[key] != pin for key, pin in route['pins'].items())
            or not hashes(files) or 'lasrecomp.exe' not in files or 'receipt.json' in files
            or host.get('layer_receipts') != prior):
        raise ValueError('The unified Play host lacks the required hooks or was sealed for a different stack.')
    if route['sources'] is not None:
        sources = host.get('module_sources')
        if (not isinstance(sources, dict)
                or {key: [list(pair) for pair in value.items()] if isinstance(value, dict) else value
                    for key, value in sources.items()}
                != {key: [list(pair) for pair in pairs] for key, pairs in route['sources'].items()}):
            raise ValueError(f'The unified Play {name} host was sealed from different module sources.')
    if route['entries'] is not None:
        entries = host.get('hook_entries')
        expected = {key: sorted(values) for key, values in route['entries'].items()}
        if (not isinstance(entries, dict) or entries.keys() != expected.keys()
                or any(not isinstance(value, list) or sorted(value) != expected[key] or len(set(value)) != len(value)
                       for key, value in entries.items())):
            raise ValueError(f'The unified Play {name} host lacks the exclusive W20H, W22 or W9T hook entries.')
    if route['switches'] is not None:
        switches = host.get('module_switches')
        if (not isinstance(switches, dict)
                or any(switches.get(key) != list(values) for key, values in route['switches'].items())):
            raise ValueError(f'The unified Play {name} host does not restate the W9T, W20H and W22 module switches.')
    return hooks, files


def verify_items(manifest, files, needs, sv_identity, moves_manifest_hash):
    games, entries = manifest.get('game_inputs'), manifest.get('files')
    item = entries.get(f'mods/{W19_MOD}/{ITEM_TABLE}') if isinstance(entries, dict) else None
    if (manifest.get('kind') != 'w19-items-02' or manifest.get('edition') != sv_identity['edition']
            or manifest.get('reference_only') is not False or not isinstance(games, dict)
            or games.get('sv') != sv_identity or not isinstance(item, dict) or ITEM_TABLE not in files
            or item.get('sha256') != files[ITEM_TABLE]):
        raise ValueError('Unified Play items-02 needs the item table built for the selected SV inputs.')
    joined, pin = manifest.get('w20_join'), manifest.get('w20_manifest_sha256')
    if (not isinstance(joined, dict) or 'w20_manifest_sha256' not in manifest
            or (pin is None and joined) or (pin is not None and (pin != moves_manifest_hash or 'w20' not in needs))):
        raise ValueError('Unified Play W19 TM joins require the exact moves-02 or moves-03b manifest and W20 receipt '
                         '(moves-03c too).')


def write_atomic(path, body):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f'.{path.name}.', delete=False) as stream:
            temp = Path(stream.name)
            stream.write(body)
        os.replace(temp, checked(path))
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def publish_settings(path, order):
    managed = {b'mods_order': order.encode('ascii'), b'mods_off': b'', b'mods_code_on': b'',
               b'rando_seed': b'', b'xbox_attack_layout': b'0', b'full_detail_models': b'0',
               b'draw_dist': b'100', b'content_stones': b'0', b'content_trade': b'0'}
    original = path.read_bytes().splitlines() if path.exists() else []
    preserved = [line for line in original if line.partition(b'=')[0].strip() not in managed]
    write_atomic(path, b'\n'.join([*preserved, *(key + b' = ' + value for key, value in managed.items())]) + b'\n')


def compose(data, za, sv, library, *, compass=None):
    """Return the one compatible host and its private launch settings, or fail before Play.

    compass is the launcher's Compass profile toggle (None selects the edition default).
    """
    stage = checked(data / 'bh')
    try:  # (XW) the hashes earlier Plays verified
        _HASHES.clear()
        _HASHES.update(json.loads((stage / 'hash-cache.json').read_text(encoding='utf-8')))
    except (OSError, ValueError):
        _HASHES.clear()
    plan_path = checked(stage / 'stack.json')
    if not plan_path.is_file():
        raise ValueError(f'Prepare a private unified Play stack first ({plan_path}).')
    plan = read_record(plan_path)
    pins = plan.get('layers')
    disabled = sorted((pins.keys() if isinstance(pins, dict) else set()) & DISABLED_LAYERS.keys())
    if disabled:
        raise ValueError(DISABLED_LAYERS[disabled[0]])
    if not hashes(pins) or pins.keys() - LAYERS.keys() or LAYERS.keys() - pins.keys() - OPTIONAL:
        raise ValueError('Unified Play needs one receipt per required layer in bh/stack.json.')
    if len(pins.keys() & {'w6', 'w6c'}) != 1:
        raise ValueError('Unified Play requires exactly one trainer provider (w6 or w6c).')
    trainer = 'w6c' if 'w6c' in pins else 'w6'
    receipts = checked(stage / 'layers')
    if {path.name for path in receipts.iterdir()} != {f'{role}.json' for role in pins}:
        raise ValueError('Unified Play layer receipts differ from bh/stack.json.')
    sources = source_identity(za, sv)
    sv_identity = {key: value for key, value in sources['sv'].items() if key != 'version'}
    edition = sv_identity['edition']
    compass = compass_profile(edition, compass)
    profile = 'compass' if compass else 'stock'
    runtime = checked(stage / 'runtime')
    mods = checked(runtime / 'mods')
    inputs = checked(runtime / 'bh-inputs')
    ordered = []
    owners, directories, mounted, auxiliaries, prior = {}, set(), set(), set(), {}
    w12_sealed, moves_manifest_hash = False, None
    layer_inputs, mh07_layers, mh09_layers, w5sv_table = {}, [], [], None
    ct_inputs = {}
    for role, dependencies in LAYERS.items():
        if role not in pins:
            continue
        layer = read_record(receipts / f'{role}.json', pins[role])
        version, mod, needs = (layer.get(key) for key in ('version', 'mod', 'requires'))
        files, side = layer.get('files'), layer.get('inputs', {})
        # BJ can supply only sealed projections after W5 has absorbed its shared encounter tables.
        inputs_only = role in INPUT_ONLY and mod is None and files == {} and bool(side)
        if (layer.get('role') != role or layer.get('channel') != 'production' or not production(version)
                or not hashes(files) or not hashes(side) or (not inputs_only and
                    (not production(mod) or not any(name.startswith('romfs/') for name in files)))):
            raise ValueError(f'Expected a production layer receipt for {role}.')
        if layer.get('sources') != sources:
            raise ValueError(f'Unified Play layer {role} was prepared for different game inputs.')
        if role == 'w9':
            dependencies += (trainer,)
        if role == 'w7' and trainer == 'w6c':
            dependencies += (trainer,)
        if role == 'w19' and mod == W19_MOD:
            dependencies += ('w18',)
        if (not hashes(needs) or any(dep not in needs for dep in dependencies)
                or any(prior.get(dep) != digest for dep, digest in needs.items())):
            raise ValueError(f'Unified Play layer {role} has missing, stale, or out-of-order dependencies.')
        if mod in mounted or (role != 'w12' and any(v and v.startswith(W12_MOD) for v in (mod, version))):
            raise ValueError(f'Conflicting unified Play mod: {mod}.')
        check_release(role, version, mod)
        if role == 'w5sv' and not inputs_only:
            raise ValueError('Unified Play W5SV v4 seals only runtime tables and mounts no RomFS.')
        if role == 'cw' and not inputs_only:
            raise ValueError('Unified Play CW seals only runtime habitat inputs and mounts no RomFS.')
        if (role, version) in MH07_RELEASES:
            mh07_layers.append(f'{role} {version}')
        if (role, version) in MH09_RELEASES:
            mh09_layers.append(f'{role} {version}')
        if (role, version) in COMPASS_RELEASES and not compass:
            raise ValueError(f'Unified Play {version} needs the Compass profile.')
        if trainer == 'w6c':
            if role == 'w4' and version != 'p1_wrld':
                raise ValueError('The W6C trainer release requires the p1_wrld root.')
            if {mod, version} & {'w6-opening-rosters', 'w7-sv-flags'}:
                raise ValueError('W6C already supplies the opening rosters and SV flags.')
        if role == 'w9' and any(value.startswith(('paldea-boss-swap', 'paldea-titan-swap', 'paldea-tera-shield-swap',
                                                  'paldea-tera-type-swap')) for value in (mod, version)):
            raise ValueError('Unified Play needs a W9 production overlay.')
        claim_romfs(files, role, owners, directories)
        if not inputs_only:
            verify_files(mods / mod, files)
            mounted.add(mod)
        input_root = inputs / role
        verify_files(input_root, side)
        if side:
            auxiliaries.add(role)
        if role == 'w12' and OVERLAY_MANIFEST in side:
            manifest = input_manifest(input_root, side, OVERLAY_MANIFEST)
            # The original Violet seal predates embedded source identity. The layer receipt binds its sources.
            legacy_violet = (version == W12_RELEASE and edition == 'violet' and manifest.get('sv_identity') is None
                             and side[OVERLAY_MANIFEST] == W12_REFERENCE_MANIFEST)
            w12_sealed = (manifest.get('mod') == version
                          and (manifest.get('sv_identity') == sv_identity or legacy_violet))
            if not w12_sealed:
                raise ValueError(f'Unified Play needs a W12 {version[len(W12_MOD):]} source manifest '
                                 'for the selected SV inputs.')
        if role == 'w12' and version == W12_RELEASE_03 and not w12_sealed:
            raise ValueError('Unified Play W12 -03 requires its sealed build-03 source manifest.')
        if role == 'w17' and version == 'w17-02':
            if not w12_sealed:
                raise ValueError('Unified Play W17 -02 requires a sealed W12 -02 source manifest.')
            manifest = input_manifest(input_root, side, OVERLAY_MANIFEST)
            if (manifest.get('mod') != mod or manifest.get('sv_identity') != sv_identity
                    or manifest.get('comment_source') != edition or manifest.get('text_image') != edition):
                raise ValueError('Unified Play needs a W17 -02 source manifest for the selected SV inputs.')
        if role == 'w17' and version == 'w17-03':
            if not w12_sealed:
                raise ValueError('Unified Play W17 -03 requires a sealed W12 source manifest.')
            verify_dex_03(input_manifest(input_root, side, W17_MANIFEST), side, files, sv_identity, compass)
            ct_inputs = side
        if role == 'cw':
            verify_cw(input_manifest(input_root, side, W17_MANIFEST), side, sv_identity, profile, ct_inputs)
        if role == 'w16' and version == 'overlay-v5-compass':
            verify_listed_overlay(input_manifest(input_root, side, OVERLAY_MANIFEST), files, mod, version)
        if role == 'w20' and version in MOVE_RELEASES:
            verify_moves(input_manifest(input_root, side, OVERLAY_MANIFEST), files, edition, version,
                         compass=compass, owners=owners)
            moves_manifest_hash = side[OVERLAY_MANIFEST]
        if role == 'w11' and version == 'bc3':
            verify_lighting(input_manifest(input_root, side, BC3_MANIFEST), files, owners)
        if role == 'w5sv':
            w5sv_table = input_root / verify_w5sv(input_manifest(input_root, side, W5SV_MANIFEST), side, profile,
                                                  layer_inputs.get('w5', {}))
        if role == 'w19' and (mod == W19_MOD or W19_MANIFEST in side or 'w20' in needs):
            verify_items(input_manifest(input_root, side, W19_MANIFEST), files, needs, sv_identity, moves_manifest_hash)
        prior[role] = pins[role]
        layer_inputs[role] = side
        ordered.append({'role': role, 'version': version, 'mod': mod, 'receipt_sha256': pins[role]})
    flag_owner = 'w6c' if trainer == 'w6c' else 'w7'
    if owners.get(SYSTEM_FLAG) != flag_owner:
        raise ValueError(f'Unified Play needs its system_flag.bin from the {flag_owner} layer.')
    verify_message_pairs(owners)
    if {path.name for path in mods.iterdir()} != mounted:
        raise ValueError('Unified Play found extra or missing mods in the private runtime folder.')
    if inputs.exists() and {path.name for path in inputs.iterdir()} != auxiliaries:
        raise ValueError('Unified Play found extra or missing layer inputs in the private runtime folder.')

    host_pins = plan.get('host')
    if not hashes(host_pins) or len(host_pins) != 1:
        raise ValueError('Unified Play needs one pinned merged host in bh/stack.json.')
    name, pin = next(iter(host_pins.items()))
    if name == 'w17-habitat':
        raise ValueError(DISABLED_LAYERS[name])
    if name in DISABLED_LAYERS or name not in HOST_ROUTES:
        raise ValueError(f'Unified Play requires the {HOST_RELEASE} or {MH07} merged host, or its {MH08} successor '
                         f'with W22 (or {MH09}, {MH10}, {MH11}).')
    if mh07_layers and name not in MH07_HOSTS:
        raise ValueError(f'Unified Play {", ".join(mh07_layers)} needs the {MH07} merged host or its {MH08} successor '
                         f'(or {MH09}, {MH10}, {MH11}).')
    if mh09_layers and name not in MH09_HOSTS:
        raise ValueError(f'Unified Play {", ".join(mh09_layers)} needs the {MH09} merged host or its {MH10}/{MH11} successors '
                         '(W20H stage 3).')
    host_dir = checked(stage / 'hosts' / name)
    host = read_record(host_dir / 'receipt.json', pin)
    hooks, files = verify_host(name, host, prior)
    game_code = {path.name: file_hash(checked(path)) for path in (library, library.with_suffix('.dll.id'))}
    if host.get('game_code') != game_code:
        raise ValueError('The unified Play host was sealed for different Z-A game code.')
    verify_files(host_dir, files, exclude=('receipt.json',))
    executable = host_dir / 'lasrecomp.exe'
    if not executable.stat().st_size:
        raise ValueError('The unified Play host executable is empty.')
    if source_identity(za, sv) != sources:
        raise ValueError('The selected game inputs changed while checking unified Play.')

    manifest = {'schema': 1, 'source_edition': edition, 'compass_profile': profile, 'sources': sources,
                'layers': ordered, 'game_code': game_code,
                'host': {'version': name, 'receipt_sha256': pin, 'sha256': files['lasrecomp.exe'], 'hooks': hooks}}
    settings = checked(runtime / 'bh.ini')
    manifest_path = checked(runtime / 'bh-stack.json')
    order = '|'.join(layer['mod'] for layer in ordered if layer['mod'] is not None)
    save = checked(runtime / 'save')
    publish_settings(settings, order)
    write_atomic(manifest_path, (json.dumps(manifest, indent=2) + '\n').encode('utf-8'))
    env = {'LARECOMP_DATA_ROOT': str(runtime), 'LARECOMP_SAVE_DIR': str(save),
           'LARECOMP_SETTINGS': str(settings), 'LARECOMP_BH_STACK_MANIFEST': str(manifest_path)}
    if w5sv_table is not None:
        # Data only: the v4 table is read when LARECOMP_W5SV is set; the composer never enables a module switch.
        env[W5SV_TABLE_ENV] = str(w5sv_table)
    write_atomic(stage / 'hash-cache.json', json.dumps(_HASHES).encode('utf-8'))  # (XW) verified: keep for next Play
    return executable, env
