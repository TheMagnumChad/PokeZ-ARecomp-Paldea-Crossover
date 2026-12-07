"""IR: -tf21 selection for the gym replay chain (HD, HH, HS, HL/HY, HR). See IE_tf21.md.

-tf21 is chosen by --tf21 or W6_TALK=tf21; the talk event itself comes from IE's generators (W6C_build.wrap_prebattle
in build_map_talk, W25C_menu.mark_prebattle in W25b_tests). Without it every name below is the sealed -tf7 one.
New names: stage dirs `r1-tf21`, labels `h?-` -> `r?-` (same length, so mount paths do not grow), temp/ir/<chain>/.
"""
import os
from pathlib import Path
import sys

TF22 = '--tf22' in sys.argv or os.environ.get('W6_TALK') == 'tf22'     # LF: -tf21 plus per-NPC trainer names
TF21 = TF22 or '--tf21' in sys.argv or os.environ.get('W6_TALK') == 'tf21'
if TF22:
    os.environ['W6_TALK'] = 'tf22'
elif TF21:
    os.environ['W6_TALK'] = 'tf21'
FLAG = '--tf22' if TF22 else '--tf21' if TF21 else '--tf7'
SUFFIX = '-tf22' if TF22 else '-tf21' if TF21 else ''  # chatgpt/{ET,HH,HS,HL}/r1<SUFFIX>
PG_DIR = 'pg2' if TF21 else 'pg'                       # PG_progression.stage_dir under Fix 20
EFFECTIVE = 'effective2' if TF21 else 'effective'      # ET_stage.assemble under Fix 20
ENV = dict(W6_TALK='tf22' if TF22 else 'tf21') if TF21 else {}
DK_RELEASE = 'chatgpt/FR/DK/release' if TF21 else 'chatgpt/DK/release'     # DK_league's Fix 20 release root
TEMP = Path('D:/Games/Paldea/temp')


def label(old):
    """Same-length slot labels: h?- (-tf7), r?- (-tf21), q?- (-tf22)."""
    return ('q' if TF22 else 'r') + old[1:] if TF21 and old.startswith('h') else old


def out(chain):
    return TEMP / ('lf' if TF22 else 'ir') / chain if TF21 else TEMP / chain


def ready(name):
    return TEMP / ('lf' if TF22 else 'ir') / name if TF21 else TEMP / name
