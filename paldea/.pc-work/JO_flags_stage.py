"""JO: JM's sidecar schema rebuilt on IJ tm-02 (adds HU_TM161_GOT, JV/JS_moves.md): 62 CV + 107 TM + 34 DS = 203.

Same code path as JM_ds_sidecar.py (IJ_tms.flag_schema over the TM names and the DS stages' CROSSOVER_DS_WON_*),
only the TM source is tm-02 and the output is a new private folder. Static only; no compiler.
  JO_flags_stage.py [--stage]    prints counts and SHA-256 pins; --stage writes D:/.../private/chatgpt/JO/ds-02
"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import JM_ds_sidecar as jm  # noqa: E402

jm.TM = jm.PRIVATE / 'chatgpt/IJ/tm-02/tm-flags/sidecar.json'
jm.TM_SHA = 'e48e19737113a3308febbf5f124bc4cbdeda1a0caf0212826f104fa0e827f80b'
jm.OUT = jm.PRIVATE / 'chatgpt/JO/ds-02'

if __name__ == '__main__':
    jm.main()
