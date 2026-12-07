"""Reuse the established owned private-desktop runner for the unmodified launcher tests."""
import argparse,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
parser=argparse.ArgumentParser();parser.add_argument('--tag',required=True);args=parser.parse_args()
assert args.tag.replace('-','').isalnum()
O=P/'private'/('launcher-windows-fixture-'+args.tag);assert not O.exists();O.mkdir();(O/'temp').mkdir()
author=P/'mailbox/run_za_judge_observation.py'
source=author.read_text();prefix=source[:source.index('\nresume=OUT.exists()')]
ns={};exec(compile(prefix,str(author),'exec'),ns)
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_','PYTHON'))}
env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(P/'private/launcher-source-dbf3b90'))
env['LP_LAUNCHER_FIXTURE_TAG']=args.tag
for key in ('TMP','TEMP','TMPDIR'):env[key]=str(O/'temp')
python=Path(r'C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
assert python.is_file() and (python.parent/'DLLs/_tkinter.pyd').is_file()
result=ns['isolated_run']([str(python),str(P/'mailbox/launcher_fixture_client_86.py')],O,env,O/'child.log',150)
print(json.dumps(result),flush=True)
if result['exit_code']:print((O/'child.log').read_text(errors='replace')[-7000:],flush=True)
assert result['exit_code']==0
assert json.loads((P/'reports'/('launcher-windows-fixture-'+args.tag+'.json')).read_text())['passed']
