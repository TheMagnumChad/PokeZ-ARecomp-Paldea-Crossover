"""W24 -sv runner: run_unified_za_qa with W24_sv_layer wrapping the held base layer.
  W24_sv_run.py <control.json> [--dry-check]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == '__main__':
    path = Path(sys.argv[1])
    value = json.loads(path.read_bytes())['w24_sv_ingredient']
    import run_unified_za_qa as qa
    # the base runner registers its layer in __main__ (W6T_trainers, CH_services, CV_raids, DK_run): do the same
    qa.LAYERS[value['base_key']] = value['base_layer']
    # W6F: flags after the control (--stock/--compass, --dlc, --doubles X, --w12 03b, --tf6) configure the base
    # generator modules (W6T reads them at import), exactly as the base runner's own command line does.
    if '--dry-check' in sys.argv[2:]:
        import W24_sv_layer
        print(W24_sv_layer.dry_check(value))
        raise SystemExit(0)
    qa.LAYERS['w24_sv_ingredient'] = 'W24_sv_layer'
    raise SystemExit(qa.main(path))
