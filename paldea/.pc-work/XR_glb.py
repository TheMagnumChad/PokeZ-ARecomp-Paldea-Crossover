"""XR: export a ported model + chosen clips to .glb (toolkit export_glb, textures baked) for a Blender pose render.
Read-only on game data; output under D:/Games/Paldea/temp/XR-render. Usage: XR_glb.py DATA_DIR folder clip [clip ...]"""
import sys
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Model, Animation, export_glb  # noqa: E402
data, f = sys.argv[1], sys.argv[2]
d = '%s/%s/%s/' % (data, f[:6], f)
anims = [Animation(d + '%s_%s.tranm' % (f, c)) for c in sys.argv[3:]]
out = 'D:/Games/Paldea/temp/XR-render/%s.glb' % f
export_glb(Model(d + f + '.trmdl'), anims, out, texture_size=512)
print(out, [a.name for a in anims])
