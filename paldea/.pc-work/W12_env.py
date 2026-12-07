"""W12: interpreter setup for the batch porter (Blender 4.5's Python 3.11 + Lumiose Toolkit sources).

Two interpreters, because no single local one has every package:
  * extraction (W12_materialize.py): D:/Games/Paldea/Tera/Tera-Setup/python/python.exe (has cryptography,
    used by the romfs reader);
  * porting (W12_port.py): Blender 4.5's Python 3.11 (has numpy), see PYTHON below.
The toolkit's Pillow only exists inside its frozen exe, so a stub `PIL` is installed for porting; any code
path that really needs Pillow (icon rendering, PNG import) raises instead of silently misbehaving.
The toolkit sources are imported in place and never edited.
"""
import sys
import types
from pathlib import Path

TOOLKIT = Path(r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit')
PYTHON = Path(r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\4.5\python\bin\python.exe')
HERE = Path(__file__).resolve().parent


def _stub_pil():
    if 'PIL' in sys.modules:
        return
    try:
        from PIL import Image  # noqa: F401
        return
    except ImportError:
        pass

    class _Missing(types.ModuleType):
        def __getattr__(self, name):
            raise RuntimeError(f'Pillow is not available in this interpreter (PIL.{self.__name__}.{name})')
    pil = types.ModuleType('PIL')
    image = _Missing('Image')
    pil.Image = image
    sys.modules['PIL'] = pil
    sys.modules['PIL.Image'] = image


def toolkit():
    """Import the toolkit with its tools/ pointed at the install. Returns (za_modding, za_portmon)."""
    _stub_pil()
    src = str(TOOLKIT / 'source')
    if src not in sys.path:
        sys.path.insert(0, src)
    import za_modding as zm
    zm.APP_DIR = str(TOOLKIT)
    zm.TOOLS = str(TOOLKIT / 'tools')
    zm.FLATC = str(TOOLKIT / 'tools' / 'flatc' / 'flatc.exe')
    zm.TEXCONV = str(TOOLKIT / 'tools' / 'texconv' / 'texconv.exe')
    tree = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\schemas\tree')   # W12_schemas.py output
    zm.SCHEMAS = str(tree if (tree / 'pokedocs').is_dir() else TOOLKIT / 'tools' / 'schemas')
    import za_portmon as pm
    pm.ZA_SCHEMAS = zm.SCHEMAS
    pm.TRMTR = str(Path(zm.SCHEMAS) / 'trinity' / 'trmtr.fbs')
    pm.TRSKL = str(Path(zm.SCHEMAS) / 'trinity' / 'trskl.fbs')
    pm.TRANM = str(Path(zm.SCHEMAS) / 'trinity' / 'tranm.fbs')
    return zm, pm


if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
