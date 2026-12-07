# Blender headless: posed-idle (frame 0) measurements per glb, by BONE (each vertex -> its dominant joint).
#   full      : top of all mesh vertices (effect meshes 'eff' out), ground = 0
#   body      : top of vertices whose dominant joint is not an appendage (tail, mane, ear, leaf, hair, crest, wing,
#               feeler/antenna, ribbon, flame) = body without the appendage
#   bottom    : lowest body vertex (hover)
#   blen      : posed horizontal extent of the body vertices (straight bodies: fish, eels)
#   spine     : uncoiled body length = longest chain through the skeleton (tree diameter over joint-to-joint
#               distances, limbs/face/appendages-except-tail out) + the mesh extent past both chain ends
# args: out.json glb [glb ...]
import bpy, sys, json, os, re
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out, glbs = argv[0], argv[1:]
if glbs and glbs[0].startswith('@'):
    glbs = open(glbs[0][1:]).read().split()
APP = re.compile(r'(^|[_\W])(tail|mane|ear|leaf|leef|hair|crest|wing|feeler|antenna|ribbon|flame|fire|tuft|petal|cloth)', re.I)
LIMB = re.compile(r'(^|[_\W])(arm|leg|hand|foot|finger|toe|eye|jaw|ear|hair|wing|mouth|tongue|lid|brow|cloth|shoulder|clav|thumb|claw|knee|elbow|wrist|ankle|leaf|mane|crest|feeler|antenna|ribbon|cheek|nose|lip|teeth|tooth|horn|beak|fin_)', re.I)
res = {}
for glb in glbs:
    stem = os.path.splitext(os.path.basename(glb))[0]
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=glb)
        sc = bpy.context.scene
        for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('mesh:')]:
            bpy.data.objects.remove(o, do_unlink=True)
        arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
        if arm:
            arm.data.pose_position = 'POSE'
        sc.frame_set(0)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        full, body, bottom, pts_by_bone, hxy = [], [], [], {}, []
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
            if re.search(r'eff', o.name, re.I):
                continue
            names = [g.name for g in o.vertex_groups]
            dom = []
            for v in o.data.vertices:
                g = max(v.groups, key=lambda x: x.weight, default=None)
                dom.append(names[g.group] if g is not None and g.group < len(names) else '')
            m = o.evaluated_get(dg).to_mesh()
            for i, v in enumerate(m.vertices):
                w = o.matrix_world @ v.co
                full.append(w.z)
                b = dom[i] if i < len(dom) else ''
                if not APP.search(b):
                    body.append(w.z)
                    hxy.append((w.x, w.y))
                    bottom.append(w.z)
                pts_by_bone.setdefault(b, []).append(w.copy())
            o.evaluated_get(dg).to_mesh_clear()
        spine = None
        if arm:
            pb = {p.name: (arm.matrix_world @ p.head) for p in arm.pose.bones}
            ok = {n for n in pb if not LIMB.search(n)}
            adj = {n: [] for n in ok}
            for p in arm.pose.bones:
                if p.name in ok and p.parent and p.parent.name in ok:
                    d = (pb[p.name] - pb[p.parent.name]).length
                    adj[p.name].append((p.parent.name, d))
                    adj[p.parent.name].append((p.name, d))

            def far(s):
                best, st, seen = (0.0, s), [(s, 0.0)], {s}
                while st:
                    n, d = st.pop()
                    if d > best[0]:
                        best = (d, n)
                    for m2, w in adj[n]:
                        if m2 not in seen:
                            seen.add(m2)
                            st.append((m2, d + w))
                return best
            if ok:
                start = max(ok, key=lambda n: len(adj[n]))
                _, a = far(start)
                L, b = far(a)
                ext = 0.0
                for e in (a, b):
                    ps = pts_by_bone.get(e, [])
                    if ps:
                        ext += max((p - pb[e]).length for p in ps)
                spine = L + ext
        res[stem] = {'full': max(full), 'body': max(body) if body else max(full),
                     'bottom': min(bottom) if bottom else min(full), 'spine': spine,
                     'blen': max(max(p[0] for p in hxy) - min(p[0] for p in hxy), max(p[1] for p in hxy) - min(p[1] for p in hxy)) if hxy else None,
                     'body_frac': len(body) / max(len(full), 1)}
    except Exception as e:  # noqa: BLE001
        res[stem] = {'error': str(e)[:100]}
json.dump(res, open(out, 'w'))
