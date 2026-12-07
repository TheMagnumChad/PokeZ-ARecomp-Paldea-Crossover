"""Audit the entire changed callback image before the private argument-return ABI run."""
import runpy
from pathlib import Path

P = Path(r'D:\Games\Paldea\pc-agent-20261114')
source = (P/'mailbox/audit_readonly_postinit_image_73.py').read_text()
for old,new in {
    'readonly-postinit-runtime-70':'argument-return-runtime-91',
    'readonly-postinit-runtime-build-70.json':'argument-return-runtime-build-91.json',
    'readonly-postinit-image-envelope-73.json':'argument-return-image-envelope-92.json',
    'readonly-postinit-fp-73':'argument-return-fp-92',
    'readonly-postinit-fp-shape-73.json':'argument-return-fp-shape-92.json',
    'readonly-postinit-disabled-selftest-73.json':'argument-return-disabled-selftest-92.json',
    'audit_compiled_readonly_postinit_image_73.py':'audit_compiled_argument_return_image_92.py',
}.items():
    assert source.count(old)==1,(old,source.count(old))
    source=source.replace(old,new)
runner=P/'mailbox/audit_private_argument_return_image_92.py'
assert not runner.exists()
runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
