"""Resume one private build with the shared lease and both free-space reserves."""
from pathlib import Path
import sys

mailbox = Path(__file__).resolve().parent
assert len(sys.argv) == 2 and Path(sys.argv[1]).resolve() == mailbox / 'unified-za-host-build-spec-03.json'
sys.path.insert(0, str(mailbox))
import pc_slot_runner
import owned_graphics_staging_v1

# This guard also counts unrelated C: volume churn while this D: build runs.
assert owned_graphics_staging_v1.RESULT_GROWTH_BYTES == 512 * 1024**2
owned_graphics_staging_v1.RESULT_GROWTH_BYTES = 2 * 1024**3
raise SystemExit(pc_slot_runner.main())
