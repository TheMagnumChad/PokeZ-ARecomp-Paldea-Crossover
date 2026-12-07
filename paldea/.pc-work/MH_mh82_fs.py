"""mh-82 = mh-84 + the install / file-system items whose inputs are complete (lead order: mh-84 first, then mh-82).

In (all default off):
  XW_content_swap.patch  services/fs.c   LARECOMP_CONTENT_SWAP   (the stated fallback of names-first; applies on the
                                                                   composed fs.c after XP 21)
  XW_fs_slow.patch       services/fs.c + kernel.c   LARECOMP_QA_FS_SLOW / _QA_FS_SLOW_MS / _QA_FS_SLOW_ON (+ FS_MBPS)
Held out (MH_labels_plan.md):
  XW_names_first.patch   anchored on upstream fs.c (its own note: "re-anchor on mh-75 before use"); its anchor
                         `free(known); if (!n) return;` is not in the composed fs.c. Back to XW for a re-anchor.
  XW_layer_index.patch   a revision of the mh-70 fs-index module source (WG2_fs_index.c), not a unit patch: needs
                         the module-revision route (XM), next fs label.
  VQ long paths          no patch written yet (VQ_long_paths.md: four places).
  Shader-prepare mode    not written (XG_launcher_shaders.md requests; headless device).
  MH_mh82_fs.py --self-test
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from MH_postedit import PostEdit  # noqa: E402

PATCHES = ['XW_content_swap', 'XW_fs_slow']
SWITCHES = ('LARECOMP_CONTENT_SWAP', 'LARECOMP_QA_FS_SLOW', 'LARECOMP_QA_FS_SLOW_MS', 'LARECOMP_QA_FS_SLOW_ON')
P = PostEdit('mh-84', 'mh-82', [HERE / f'{n}.patch' for n in PATCHES], [], SWITCHES,
             gate_line=lambda M: __import__('MH_mh84_trace').gate_line(M), plan_key='fs_82',
             note='XW content swap + slow-disk QA (default off)',
             sources=(*(HERE / f'{n}_check.py' for n in PATCHES if (HERE / f'{n}_check.py').exists()), Path(__file__)))
prepared = P.prepared
self_test = P.self_test

if __name__ == '__main__':
    self_test() if sys.argv[1:] == ['--self-test'] else print(__doc__)
