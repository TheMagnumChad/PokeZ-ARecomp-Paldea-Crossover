"""Portable opacity policy for the original Academy window Effect."""


DAWN, DAY, DUSK, NIGHT, MIDNIGHT = 14400, 28800, 57600, 72000, 86400


def opacity(seconds, *, exact_draw, fresh):
    """Return None for unrelated draws, or a 0–1 scale for the qualified Effect."""
    if not exact_draw:
        return None
    if not fresh or seconds is None or not 0 <= seconds < MIDNIGHT:
        return 0.0
    ramp = min((seconds - DAWN) / (DAY - DAWN), (NIGHT - seconds) / (NIGHT - DUSK))
    t = min(1.0, max(0.0, ramp))
    return t * t * (3.0 - 2.0 * t)


def portable_c():
    """Generate the same policy for a future private host splice."""
    return f'''/* Call only after authenticating the current room and Effect draw. */
static float qa_academy_window_opacity(float seconds, bool fresh) {{
    if (!fresh || !(seconds >= 0.0f && seconds < {MIDNIGHT}.0f)) return 0.0f;
    float rise = (seconds - {DAWN}.0f) / {DAY - DAWN}.0f;
    float fall = ({NIGHT}.0f - seconds) / {NIGHT - DUSK}.0f;
    float t = rise < fall ? rise : fall;
    if (t <= 0.0f) return 0.0f;
    if (t >= 1.0f) return 1.0f;
    return t * t * (3.0f - 2.0f * t);
}}
'''.encode('ascii')


if __name__ == '__main__':
    def qualified(second, fresh=True):
        return opacity(second, exact_draw=True, fresh=fresh)

    assert [qualified(n) for n in (0, DAWN, (DAWN + DAY) / 2, DAY, DUSK, (DUSK + NIGHT) / 2, NIGHT, MIDNIGHT - 1)] \
        == [0., 0., .5, 1., 1., .5, 0., 0.]
    assert all(qualified(n) == 0. for n in (None, -1., MIDNIGHT, float('nan'), float('inf')))
    assert qualified(DAY, fresh=False) == 0. and opacity(DAY, exact_draw=False, fresh=True) is None
    for boundary in (DAWN, DAY, DUSK, NIGHT):
        assert max(abs(qualified(boundary + dt) - qualified(boundary)) for dt in (-1, 1)) < 2e-8
    assert all(qualified(n + 1) > qualified(n) for n in range(DAWN, DAY))
    assert all(qualified(n + 1) < qualified(n) for n in range(DUSK, NIGHT))
    print('Window opacity passed phase boundaries, smooth progression, unrelated-draw and missing-clock checks.')
