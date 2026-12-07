"""XP round 6: race test. The host translates the game's command lists on a render thread about a frame behind the
game (nvn/objects.c: 'The render thread runs about a frame behind the game') and snapshots uniform buffers at
translation, so per-frame skinning data the game has already rewritten would be read stale or torn.
LARECOMP_RENDER_THREAD=0 (existing switch, nvn/rqueue.c) translates on the game thread at submit: no lag, no race.
  80r : 78c (75a setup, scenery removed, cbuf logs, BLOCKED 12) + LARECOMP_RENDER_THREAD=0
Usage: XP_specs80.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
print(clone('78c', '80r', 'XP 80r: 78c (blocked 12, planes-free scenery) + LARECOMP_RENDER_THREAD=0: command lists translated on '
            'the game thread at submit (no one-frame lag). Clean => the deferred-translation race; still blocked => not it. '
            'Expect lower fps.', env={'LARECOMP_RENDER_THREAD': '0'}))
