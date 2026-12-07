"""Encode two artwork renders into the Mega form's native team-bar portrait slots."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_delibird_live_revision import OUT, native
from delibitite_icon import encode_native_sprite
from violet_scene_dependencies import Archive, _Budget, fnv
from za_native_trace_packs import INPUT, load_archive_index


def main():
    sources = OUT/'portraits'
    assert json.loads((sources/'report.json').read_text())['normal_and_shiny_rendered']
    game = INPUT/'za/romfs.bin'
    _, owners, _, _ = load_archive_index(game)
    owner, = [n for n in owners if n and 'pm0225_00_00iconpm0225_00_00_00_1.bntx.trpak' in n]
    with game.open('rb') as stream:
        arc = Archive(game, stream, _Budget())
        for variant, label in enumerate(('normal', 'shiny')):
            stock = f'pm0225_00_00_00_{variant}'
            name = f'pm0225_51_00_00_{variant}'
            _,template = arc.member(owner, fnv(native.SOURCE_FOLDER+f'icon/{stock}.bntx'), decode=True)
            source = Image.open(sources/f'{label}.png').convert('RGBA').resize((160, 160), Image.Resampling.LANCZOS)
            raw, preview = encode_native_sprite(template, name, source)
            pixels = np.array(preview)
            reference = np.array(source, np.float32)
            assert pixels[0,0,3] == 0 and 5_000 < np.count_nonzero(pixels[:, :, 3] > 245) < 24_000
            assert np.abs(pixels[:, :, 3]-reference[:, :, 3]).mean() < 2
            assert np.abs(pixels[reference[:, :, 3] > 250, :3]-reference[reference[:, :, 3] > 250, :3]).mean() < 5
            pixels[pixels[..., 3] == 0, :3] = 0
            Image.fromarray(pixels).save(sources/f'{label}-160.png')
            path = OUT/'romfs'/native.DEST_FOLDER/f'icon/{name}.bntx'
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as file:
                file.write(raw)
    print('Both 160×160 native team portraits passed alpha and color readback.', flush=True)


if __name__ == '__main__':
    main()
