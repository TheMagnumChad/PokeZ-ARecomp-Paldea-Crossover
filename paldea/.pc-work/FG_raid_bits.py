"""FG reference codec for the W7 CV_V1 per-save section."""


def encode(schema, completed):
    aliases = schema['aliases']
    bits = bytearray((len(aliases) + 3) // 4)
    if not completed <= set(aliases):
        raise ValueError('Unknown CV raid alias')
    for i, alias in enumerate(aliases):
        if alias in completed:
            bits[i // 4] |= 3 << (2 * (i % 4))
    return bytes(bits)


def decode(schema, bits):
    aliases = schema['aliases']
    if len(bits) != (len(aliases) + 3) // 4:
        raise ValueError('Invalid CV state size')
    completed = set()
    for i, alias in enumerate(aliases):
        state = (bits[i // 4] >> (2 * (i % 4))) & 3
        if state == 3:
            completed.add(alias)
        elif state:
            raise ValueError('Partial CV payout')
    return completed
