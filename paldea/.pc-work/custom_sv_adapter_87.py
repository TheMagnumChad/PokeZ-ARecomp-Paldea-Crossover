"""Delegate the custom launcher to the validated persistent Violet prototype and its existing slot owner."""
import argparse,importlib.util,json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
entry=P/'playable/native-prototype-02/play.py'
parser=argparse.ArgumentParser();parser.add_argument('--smoke',type=Path);parser.add_argument('--check',action='store_true');args=parser.parse_args()
spec=importlib.util.spec_from_file_location('private_current_sv_play',entry)
play=importlib.util.module_from_spec(spec);spec.loader.exec_module(play)
if args.smoke is None:
    sys.argv=[str(entry)]+(['--check'] if args.check else [])
    raise SystemExit(play.main())
option_path=args.smoke.resolve(strict=True)
assert option_path.is_relative_to((P/'private').resolve())
options=json.loads(option_path.read_text());assert set(options)=={'profile','input','presents','shots','shots_dir','receipt'}
for name in ('profile','input','shots_dir','receipt'):
    assert Path(options[name]).resolve().is_relative_to((P/'private').resolve()),name
assert isinstance(options['presents'],int) and 1200<=options['presents']<=10000
slot_path,config_path=play.prepare_spec(Path(options['profile']),hidden=True)
slot=json.loads(slot_path.read_text());slot['timeout_seconds']=210
slot_path.write_text(json.dumps(slot,indent=2)+'\n')
config=json.loads(config_path.read_text())
config['extra_env']={'LP_EXIT_AFTER_PRESENTS':str(options['presents']),'TOTK_INPUT_SCRIPT':options['input'],
    'TOTK_SHOTS':options['shots'],'TOTK_SHOTS_DIR':options['shots_dir']}
config_path.write_text(json.dumps(config,indent=2)+'\n')
Path(options['receipt']).write_text(json.dumps({'slot_spec':str(slot_path),'session_config':str(config_path),
    'exact_existing_prototype_and_authoritative_runner':True},indent=2)+'\n')
raise SystemExit(subprocess.run([str(play.PYTHON),str(P/'mailbox/wait_for_slot.py'),str(slot_path)],
    creationflags=subprocess.CREATE_NO_WINDOW).returncode)
