"""Exact reference for the planned Mega/Tera passive-drain rule.

WORLD-INTEGRATION.md defines the desired rule. The stock Plus Move and
daylight replays observe HUD fill samples, which supply no passive debit
or timing inputs for this reference.

Use the cumulative debit that the native Mega rate and timing would request
from a full meter. Include zero debit while the native timer is paused.
The source has to produce that amount throughout Tera, including after
the matching Mega meter would have expired. Keep fractional amounts until
the meter output is quantized. Plus spending and charge gain belong to the
existing meter and are excluded from this passive-only comparison.

Compare the two zero crossings on the verified native clock in a live test.
Quantized observations and irregular debit cadence can obscure the elapsed
time ratio even when the pre-clamp debit ratio is exact.
"""

from fractions import Fraction


def passive_charge(
    starting_charge: int | Fraction, native_requested_debit: int | Fraction
) -> tuple[Fraction, Fraction]:
    """Return remaining Mega and Tera charge at the same timing sample."""
    if type(starting_charge) not in (int, Fraction) or type(native_requested_debit) not in (int, Fraction):
        raise TypeError('Charge and requested debit must be exact integers or fractions')
    if starting_charge <= 0 or native_requested_debit < 0:
        raise ValueError('Starting charge must be positive and requested debit cannot be negative')
    starting_charge = Fraction(starting_charge)
    native_requested_debit = Fraction(native_requested_debit)
    return (
        max(Fraction(0), starting_charge - native_requested_debit),
        max(Fraction(0), starting_charge - native_requested_debit / 2),
    )


def self_test() -> None:
    assert passive_charge(3, 0) == (3, 3)
    assert passive_charge(3, 1) == (2, Fraction(5, 2))
    assert passive_charge(3, Fraction(1, 2)) == (Fraction(5, 2), Fraction(11, 4))
    assert passive_charge(3, 3) == (0, Fraction(3, 2))
    assert passive_charge(3, 4) == (0, 1)
    assert passive_charge(3, 20) == (0, 0)
    # One exact quantum per eligible tick, with a paused presentation after tick 1.
    eligible_ticks = (0, 1, 1, 2, 3, 4, 5, 6)
    charges = [passive_charge(3, tick) for tick in eligible_ticks]
    assert charges[1] == charges[2]
    mega_zero_tick = next(tick for tick, (mega, _) in zip(eligible_ticks, charges) if mega == 0)
    tera_zero_tick = next(tick for tick, (_, tera) in zip(eligible_ticks, charges) if tera == 0)
    assert tera_zero_tick == 2 * mega_zero_tick
    for inputs, error in (((0, 0), ValueError), ((3, -1), ValueError), ((3, 0.5), TypeError)):
        try:
            passive_charge(*inputs)
        except error:
            continue
        raise AssertionError(f'Accepted invalid passive charge inputs {inputs}')


if __name__ == '__main__':
    self_test()
    print('Exact half-debit, pause, and zero-crossing checks passed for the designed meter.')
