"""LH: read-only dump of Z-A's HidInputSetting.bin from the private romfs image (output stays on D:)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from BI_items import read_members
GAME = Path('D:/Games/Paldea/pc-agent-20261114/private/world-integration-inputs-01/za')
OUT = Path('D:/Games/Paldea/temp/lh')
OUT.mkdir(parents=True, exist_ok=True)
NAME = 'system/hid/Setting/HidInputSetting.bin'
data = read_members(GAME, [NAME])[NAME]
(OUT / 'HidInputSetting.bin').write_bytes(data)
print(len(data))
