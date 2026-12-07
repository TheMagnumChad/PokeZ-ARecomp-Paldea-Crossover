"""TR-W16-1 runner (lead thread): run_unified_za_qa with one extra LAYERS entry for W16 (no edit to the shared runner)."""
import sys

import run_unified_za_qa as qa

qa.LAYERS['w16_behavior_ingredient'] = 'za_w16_layer'

if __name__ == '__main__':
    raise SystemExit(qa.main(sys.argv[1]))
