"""W4V (Claude child, W4 visuals): why the textured Paldea ground renders dark teal (lead, w4-ws-ground-a01).

Measured (static, 2026-11-30):
  * The converted layer textures are exact: Violet vs Z-A layer means agree within 0.5/255 (grass layer 0:
    (45.0, 123.2, 58.7) vs (44.9, 123.1, 59.1); sand 31: (176.8, 140.4, 102.7) vs (177.2, 140.6, 102.9)), variance
    kept. So it is not an sRGB/linear mistake in the conversion.
  * In the frame, lit grass is (8.7, 107.0, 65.1) at f9600 and (5.8, 106.2, 63.3) at f10700: red x0.13-0.19, green
    x0.87, blue x1.07-1.10 of the texture, while the player's skin and Violet trees look normal. A global light
    cannot remove 85% of one channel only, so something multiplies the ground albedo per channel.
  * The Poco junction's splat is ~90% layer 0 at full weight (paths are 1-3-texel strips), so all-grass is right.
  * Z-A's GroundVertexBlend3MT mesh stores COLOR as W32_X32_Y32_Z32_FLOAT; Lumiose's only sampled blend mesh
    (t1_g21_1, 42 vertices) has channel0 -0.46..0.89, channel1 == channel2 (-0.46..0.01), channel3 1.0. W4 writes
    (weight, 0, 0, 1). Whether the shader tints by vertex RGB, reads the weight from another channel, or applies
    a palette from the envelope cannot be settled from 42 vertices -> one-tile in-game bisect:

  p1_vga1  control: W4's blend ground as staged in p1_wrld (05_01, plants)
  p1_vgb1  every layer's albedo = neutral grey 128: shows the light/env tint alone (grey stays grey -> material)
  p1_vgc1  vertex colour (1, 1, 1, weight): white RGB, weight in channel 3
  p1_vgd1  vertex colour (weight, 1, 1, 1): weight in channel 0 as now, white elsewhere

Reading: compare the lit grass red/green ratio with the texture's (45/123 = 0.37). The variant that keeps it
(and shows the sand paths) names the encoding; vgb1 separates lighting from material.

usage: W4V_ground.py --stage    HEAVY-light D: writes (4 x ~60 MB) + writes the 4 run specs (slot job)
       W4V_ground.py --child <variant> <area>   (internal)
"""
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

VARIANTS = [('p1_vga1', 'w4v-gnd-ctl-a01', 'control', 'W4 blend ground as in p1_wrld'),
            ('p1_vgb1', 'w4v-gnd-grey-b01', 'grey', 'all ground layer albedos neutral grey 128 (lighting tint alone)'),
            ('p1_vgc1', 'w4v-gnd-vc3-a01', 'vc_w3', 'vertex colour (1,1,1,weight)'),
            ('p1_vgd1', 'w4v-gnd-vc0-a01', 'vc_w0', 'vertex colour (weight,1,1,1)'),
            ('p1_vge1', 'w4v-gnd-zaalb-b01', 'za_alb', "every layer albedo = Z-A's own stock ground albedo (t1_g_ground01)")]
# Round 1 (2026-11-30): ctl/vc3/vc0 ran; lit grass identical to 0.1/255 in all three at f9060 (vertex colour does
# not tint the ground: ruled out). grey failed to stage (256 px array vs the 512 px template). Round 2 = grey + za_alb.
ROUND2 = ('grey', 'za_alb')


def patch(variant):
    import numpy as np
    import W4_ground_blend as G
    if variant in ('vc_w3', 'vc_w0'):
        original = G.sub_mesh

        def sub_mesh(*a, **k):
            anchor, pts, parts, index, stream = original(*a, **k)
            rec = np.frombuffer(stream, np.uint8).reshape(-1, G.STRIDE).copy()
            col = rec[:, 36:52].copy().view('<f4').reshape(-1, 4)
            w = col[:, 0].copy()
            col[:] = 1.0
            col[:, 3 if variant == 'vc_w3' else 0] = w
            rec[:, 36:52] = col.astype('<f4').view(np.uint8).reshape(-1, 16)
            return anchor, pts, parts, index, rec.tobytes()
        G.sub_mesh = sub_mesh
    elif variant == 'grey':
        original = G.layer_files

        def layer_files(layers=range(G.LAYERS)):
            import W10C_tex as T
            out = original(layers)
            src = G.za_sources()
            import za_formats as zf
            t = zf.Bntx(src['alb']).textures[0]
            grey = np.full((t.height, t.width, 4), 128, np.uint8)       # template size (512), not the layer size
            grey[..., 3] = 255
            for k in layers:
                out[G.layer_path(k, 'alb')] = T.encode_into(grey, src['alb'])
            return out
        G.layer_files = layer_files
    elif variant == 'za_alb':
        original = G.layer_files

        def layer_files(layers=range(G.LAYERS)):
            out = original(layers)
            stock = G.za_sources()['alb']                                # Z-A's own ground albedo, unchanged bytes
            for k in layers:
                out[G.layer_path(k, 'alb')] = stock
            return out
        G.layer_files = layer_files


def child(variant, area):
    os.environ.pop('W4_GROUND_SHARED_LAYERS', None)
    patch(variant)
    sys.argv = ['W4_area_scene.py', '--tiles', '05_01', '--area', area, '--visible', '--plants']
    runpy.run_path(str(HERE / 'W4_area_scene.py'), run_name='__main__')


def stage():
    from W4_regions import run_watched
    import W4V_specs
    summary = {}
    for area, label, variant, why in VARIANTS:
        if variant not in ROUND2:
            continue
        try:
            out, peak = run_watched(['W4V_ground.py', '--child', variant, area], dict(os.environ))
            summary[area] = {'variant': variant, 'peak_gb': peak, 'tail': out.strip()[-300:]}
        except SystemExit as error:
            summary[area] = {'variant': variant, 'error': str(error)[-800:]}
        print(area, json.dumps(summary[area])[:400], flush=True)
    staged = [summary[a]['variant'] for a in summary if 'error' not in summary[a]]
    summary['run_specs'] = W4V_specs.write(['ground'], ground_variants=staged)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--child']:
        child(a[1], a[2])
    elif a[:1] == ['--stage']:
        stage()
    else:
        raise SystemExit(__doc__)
