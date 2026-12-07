"""Run the exact Task044 Windows modes plus observation/argument preparer checks."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_readonly_postinit_fixture_72.py').read_text()
for old,new in {
    "('readonly-source-'+args.commit)":"('argument-source-'+args.commit)",
    'private/readonly-postinit-fixture-72':'private/argument-enum-fixture-95',
    'reports/readonly-postinit-fixture-72.json':'reports/argument-enum-fixture-95.json',
    "if 'observation' in name]":"if 'observation' in name or 'argument' in name]",
    'observation_preparer_tests':'observation_and_argument_preparer_tests',
}.items():
    assert source.count(old)==1,(old,source.count(old))
    source=source.replace(old,new)
runner=P/'mailbox/run_private_argument_enum_fixture_95.py'
assert not runner.exists();runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
