"""VY round 73d/e: combined terrain look (+ real SV cliffs and the memory lift) on the vhn-72g env."""
from LEAD_clone_vh import clone

THREE = ['vy24-seabed/vy24-seabed.json', 'vy23-boxuv/vy23-boxuv.json', 'vy13-overlay/vq-vy13-variants.json|env']

if __name__ == '__main__':
    print(clone('72g', '73d', 'VY 73d combined look: 72g + vy24-seabed (sea to the horizon) + vy23-boxuv (replaces vy14: island fix '
                '+ side-projected steep faces) + vy13-env (neutral ambient). No file written by two of these layers.',
                drop=['vq-vy14-variants.json|ground'], add=THREE))
    print(clone('72g', '73e', 'VY 73e: 73d + real SV cliffs beside the court always-loaded (vy12 all: res + 24 cliff/rock models in '
                'p1_bk0401/0501, drawn opaque by vy17) + WH memory lift fit800 (LARECOMP_APP_MEMORY_MB=4085). fit800 is UNPROVEN '
                'in game: only plus2g/5333 has arrived with extra always-loaded content (36e). NOT-ARRIVED here = fit800 too small.',
                drop=['vq-vy14-variants.json|ground', 'vy5-overlay.json|res'],
                add=THREE + ['vy12-overlay/vq-vy12-variants.json|all', 'wh-overlay/wh-overlay.json|fit800'],
                env={'LARECOMP_APP_MEMORY_MB': '4085', 'LARECOMP_WH_HEAP_TRACE': '1'}))
