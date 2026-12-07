"""Start the existing native Z-A runtime through the authoritative shared slot and separate persistent save."""
import argparse,json,subprocess,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
PYTHON=Path(r'C:\Games\Paldea\KarPur\python\python.exe')
ROOT=P/'private/custom-launcher-za-data-01'
parser=argparse.ArgumentParser();parser.add_argument('--smoke',type=Path);parser.add_argument('--check',action='store_true');args=parser.parse_args()
assert (ROOT/'save').is_dir() and (ROOT/'settings.ini').is_file()
slot={'label':'paldea-launcher-za-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8],
    'purpose':'Custom launcher: existing native ZA systems, separate save/settings, authoritative shared-slot lifetime',
    'command':[str(PYTHON),str(P/'mailbox/custom_za_session_87.py')],
    'cwd':str(ROOT),'timeout_seconds':3600}
session=ROOT/'sessions'/slot['label'];session.mkdir(parents=True)
config={'session':str(session),'profile':str(ROOT/'save'),'settings':str(ROOT/'settings.ini'),
    'hidden':False,'input':'','exit_frame':0}
if args.smoke is not None:
    path=args.smoke.resolve(strict=True);assert path.is_relative_to((P/'private').resolve())
    value=json.loads(path.read_text());assert set(value)=={'profile','input','exit_frame','receipt'}
    assert Path(value['profile']).resolve().is_relative_to((P/'private').resolve())
    assert Path(value['receipt']).resolve().is_relative_to((P/'private').resolve())
    assert isinstance(value['exit_frame'],int) and 1200<=value['exit_frame']<=5000
    config.update(profile=value['profile'],hidden=True,input=value['input'],exit_frame=value['exit_frame'])
    slot['timeout_seconds']=210
    Path(value['receipt']).write_text(json.dumps({'session':str(session),'native_original_library':True},indent=2)+'\n')
config_path=session/'session.json';config_path.write_text(json.dumps(config,indent=2)+'\n')
slot['command'].append(str(config_path))
slot_path=session/'slot-spec.json';slot_path.write_text(json.dumps(slot,indent=2)+'\n')
runner=P/'mailbox/pc_slot_runner.py'
if args.check:
    raise SystemExit(subprocess.run([str(PYTHON),str(runner)],creationflags=subprocess.CREATE_NO_WINDOW).returncode)
if args.smoke is not None:runner=P/'mailbox/wait_for_slot.py'
raise SystemExit(subprocess.run([str(PYTHON),str(runner),str(slot_path)],creationflags=subprocess.CREATE_NO_WINDOW).returncode)
