"""Exercise protected close and fatal altered duplicate in separate disposable native children."""
import runpy,sys
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
for tag,variant in (('105','protected_error'),('106','fatal_altered_duplicate')):
    sys.argv=[str(P/'mailbox/run_native_enum_live_104.py'),'--tag',tag,'--variant',variant]
    runpy.run_path(sys.argv[0],run_name='__main__')
