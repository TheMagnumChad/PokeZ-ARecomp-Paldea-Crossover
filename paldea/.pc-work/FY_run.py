import sys
from pathlib import Path
import run_unified_za_qa as qa

if __name__ == '__main__':
    qa.LAYERS.update(w4_area_ingredient='FY_layer', w4z_ingredient='FY_layer')
    raise SystemExit(qa.main(Path(sys.argv[1])))
