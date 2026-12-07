"""Render private catalogue icons from the fitted backpack meshes using the W10 previewer."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_preview as preview


def main(root, *items):
    root = Path(root)
    preview.zt.set_game_root(str(root / 'romfs'))
    for model, icon, hidden in zip(items[::3], items[1::3], items[2::3], strict=True):
        scene = preview.setup()
        scene.render.film_transparent = True
        scene.render.resolution_x = scene.render.resolution_y = 256
        objects = preview.load(str(root / 'romfs' / model), hide={hidden})
        if len(objects) != 1:
            raise ValueError(f'Expected one visible backpack mesh for {icon}')
        target = root / icon
        preview.shoot(scene, objects, target.with_suffix(''), views=('back',), zooms=((1.12, ''),))
        target.with_name(target.stem + '_back.png').rename(target)


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
