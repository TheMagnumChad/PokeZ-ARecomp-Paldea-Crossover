"""Use the existing hidden, muted, private-save replay for the Mega model fixture."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_unified_za_qa as qa
from delibird_model_fixture import NAMES,verify

control=json.loads(Path(sys.argv[1]).read_text())
assert control['label'] in NAMES and control['delibird_model_fixture']==control['label']
qa.LAYERS['delibird_model_fixture']='delibird_model_fixture'
if NAMES[control['label']]=='model':
    from inspect_delibird_shared_links import inspect_links
    inspect_links()
status=qa.main()
readback=verify(control['label'])
raise SystemExit(0 if status==0 and readback else 1)
