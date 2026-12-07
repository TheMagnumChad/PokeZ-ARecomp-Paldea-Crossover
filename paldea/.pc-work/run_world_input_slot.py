"""Set the storage budget for this one private merge and use the normal slot runner."""
from pathlib import Path
import runpy
import sys

mailbox = Path(__file__).resolve().parent
assert len(sys.argv) == 2 and Path(sys.argv[1]).resolve() == mailbox / 'world-input-stage-spec-03.json'
sys.path.insert(0, str(mailbox))
import pc_slot_runner
import owned_graphics_staging_v1

# The two temporary input NCAs and merged image coexist until Tera verifies them.
assert owned_graphics_staging_v1.GROWTH_BYTES == 8 * 1024**3
owned_graphics_staging_v1.GROWTH_BYTES = 32 * 1024**3
sys.argv[0] = str(mailbox / 'pc_slot_runner.py')
raise SystemExit(pc_slot_runner.main())
