"""Render a private alpha icon from the staged wardrobe item."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_preview as preview


def main(root, category, model, hidden):
    root = Path(root)
    preview.zt.set_game_root(str(root / 'romfs'))
    scene = preview.setup()
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 256
    objects = preview.load(str(root / 'romfs' / model), hide=set(hidden.split(',')) - {''})
    if not objects:
        raise ValueError('Wardrobe icon has no selected geometry')
    if category == 'gloves':
        import bmesh

        for obj in objects:
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            bmesh.ops.delete(mesh, geom=[v for v in mesh.verts if v.co.x < 0], context='VERTS')
            mesh.to_mesh(obj.data)
            mesh.free()
    if category == 'eyewear':
        for obj in objects:
            if 'lens' not in obj.name:
                continue
            material = obj.data.materials[0].copy()
            obj.data.materials[0] = material
            shader = material.node_tree.nodes['Principled BSDF']
            shader.inputs['Alpha'].default_value = 0.15
            material.surface_render_method = 'DITHERED'
    view = 'q' if category in ('shoes', 'gloves', 'hats') else 'front'
    target = root / 'icons/item'
    preview.shoot(scene, objects, target, views=(view,), zooms=((1.25, ''),))
    target.with_name(f'item_{view}.png').rename(target.with_suffix('.png'))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
