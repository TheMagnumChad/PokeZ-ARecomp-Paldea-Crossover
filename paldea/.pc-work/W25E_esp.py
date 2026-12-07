"""Static ESP attempt fixture. Times are seconds from the rendered prompt."""
from secrets import token_hex

def esp_sequence(r, n, seed='w25b-esp'):
    """SV rule (read): each call picks one of the four emotions at random and rerolls (up to 5 times) to avoid a
    third repeat. Fixed per build (seeded) so data, host and fixture agree."""
    import random
    rng = random.Random(f'{seed}-{r}')
    emos = ('joy', 'anger', 'surprise', 'excite')
    out = []
    for _ in range(n):
        e = rng.choice(emos)
        tries = 0
        while len(out) >= 2 and out[-1] == out[-2] == e and tries < 5:
            e, tries = rng.choice(emos), tries + 1
        out.append(e)
    return out


def new_attempt(round_number, seed=None):
    from W25b_tests import ESP_CALLS
    return esp_sequence(round_number, ESP_CALLS[round_number], token_hex(16) if seed is None else seed)


def attempts(round_number, count, seed='w25b-esp'):
    """IU: `count` pre-drawn sequences for one round, one per in-game attempt (rotated on each start/retry).
    Attempt 0 keeps the sealed build seed, so a one-attempt stage is unchanged."""
    from W25b_tests import ESP_CALLS
    out = [esp_sequence(round_number, ESP_CALLS[round_number], seed if j == 0 else f'{seed}-try{j}')
           for j in range(count)]
    if count > 1 and len({tuple(s) for s in out}) != count:
        raise ValueError('attempt sequences repeat; change the seed')
    return out


def verdict(prompts, responses):
    from W25b_tests import ESP_BUTTON, ESP_FAIL_SCORE, ESP_WINDOW_S
    score = right = 0
    for emotion, (button, elapsed) in zip(prompts, responses, strict=True):
        hit = button == ESP_BUTTON[emotion] and 0 <= elapsed < ESP_WINDOW_S
        right += hit
        score += 1 if hit else -1
        if score <= ESP_FAIL_SCORE:
            return 'fail'
    return 'perfect' if right == len(prompts) else 'pass'


if __name__ == '__main__':
    from W25b_tests import ESP_BUTTON, ESP_CALLS, ESP_WINDOW_S
    for number in ESP_CALLS:
        first = new_attempt(number)
        assert verdict(first, [(None, 0)] * len(first)) == 'fail'
        retry = new_attempt(number)
        hits = [(ESP_BUTTON[e], 0) for e in retry]
        assert verdict(retry, hits) == 'perfect'
        hits[0] = (hits[0][0], ESP_WINDOW_S)
        assert verdict(retry, hits) == 'pass'
    for number in ESP_CALLS:
        a = attempts(number, 4)
        assert a[0] == new_attempt(number, seed='w25b-esp') and len({tuple(s) for s in a}) == 4
    print('Both rounds passed miss, fresh retry, deadline, ordinary pass and perfect fixtures.')
