"""Reproduce the BW3 measurements, the local Violet reference and the two daylight estimates."""

from hashlib import sha256
from io import BytesIO
import json
from math import pi

import numpy as np
from PIL import Image, ImageStat

import BC3_assets as bc3
import BW_compare
import W4_ground_blend as ground
import W12_env
from W9_archive import Game


def sample(path, coords, side, size):
    with Image.open(path) as image:
        if image.size != size:
            raise ValueError(f'Unexpected camera resolution for {path}')
        return [np.array(ImageStat.Stat(image.crop((x, y, x + side, y + side))).mean[:3]) for x, y in coords]


def main():
    qa = BW_compare.QA
    near, upper, sky = (620, 1280), (1860, 320), (1400, 100)
    samples = {}
    for variant in ('grey-off', 'grey-on', 'violet-on'):
        run = qa / f'bw-{variant}-03'
        evidence = json.loads((run / 'bw-evidence.json').read_bytes())
        if evidence['label'] != run.name or evidence['host'] != 'za-mh-06' or evidence['frame'] != 9060:
            raise ValueError('Unexpected BW3 evidence')
        for frame, coords in [(9060, [near, upper]), (10400, [near, sky, upper])]:
            rows = sample(run / f'data/build/frames/frame_{frame:05}.png', coords, 80, (2880, 1620))
            samples[variant, frame] = rows
            print(variant, frame, [v.round(1).tolist() for v in rows])
            if frame == 9060 and any(not np.allclose(row.round(1), evidence['patches'][name]) for
                                     row, (name, _, _) in zip(rows, BW_compare.PATCHES)):
                raise ValueError('BW3 patch means differ from the original receipt')

    ref = qa.parent / 'violet-reference-poco-decode-01/qa/resume-poco-path-01'
    capture = ref / 'frames/f03780.png'
    receipt = json.loads((ref / 'receipt.json').read_bytes())
    if not receipt['passed'] or receipt['frame_sha256'][capture.name] != sha256(capture.read_bytes()).hexdigest():
        raise ValueError('Unverified Violet reference capture')
    refs = sample(capture, [(320,158), (382,152), (350,128), (158,4)], 14, (480,270))
    print('Violet reference', [v.round(1).tolist() for v in refs])

    W12_env.toolkit()
    import za_formats
    name = ground.VIOLET_GLOBAL['color']
    texture = za_formats.Bntx(ground._resolve('violet', [name])[name]).textures[0]
    with Image.open(BytesIO(texture.to_dds())) as image:
        if texture.array_len != 60 or image.size != (256, 256):
            raise ValueError('Unexpected Violet terrain array')
        texels = np.asarray(image.convert('RGB'))  # First array slice, mip zero, BC7 sRGB.
    linear, srgb = ground.to_linear, ground.to_srgb8
    grass = linear(texels).mean((0, 1))
    grey = linear([132, 130, 132])
    donor = bc3.summary(bc3.get_sources([bc3.MASTER])[bc3.MASTER][1])
    with Game('za') as game:
        host = bc3.summary(game.read_required(bc3.ZA_MASTER))

    def noon(profile, key, channel=0):
        row = profile[key]
        if row['keys'] and row['keys'][channel]:
            times, values = zip(*row['keys'][channel])
            return np.interp(12, times, values)
        return row['base'][channel]

    ambient = noon(donor, 'ProbeMain.DiffuseProbeIntensity')
    sun = noon(donor, 'dir_0.Intensity')
    host_sun = noon(host, 'dir_0.Intensity')
    hue = np.array([noon(donor, 'dir_0.Color', i) for i in range(3)])

    def irradiance(cosine):
        return ambient + sun * hue * cosine / pi

    gain = linear(refs[0])[1] / (grass * irradiance(1))[1]
    print('Grass sRGB / linear means', texels.mean((0,1)).round(2), grass.round(5))
    print('Daylight gain fitted to only reference green', round(gain, 3))
    shade = samples['grey-on', 9060][1]
    for frame, index in [(9060, 0), (9060, 1), (10400, 0)]:
        observed = samples['grey-on', frame][index]
        cosine = np.clip((linear(observed)[1] / linear(shade)[1] - 1) * ambient * pi / host_sun, 0, 1)
        print(frame, index, 'effective cosine', round(cosine, 3),
              'donor-look grey / grass', srgb(grey * irradiance(cosine) * gain), srgb(grass * irradiance(cosine) * gain))
        for variant in ('grey-on', 'violet-on'):
            shadow = linear(samples[variant, 9060][1])
            current = linear(samples[variant, frame][index])
            print(variant, 'sun-only proxy', srgb(shadow + (current - shadow) * sun / host_sun))


if __name__ == '__main__':
    main()
