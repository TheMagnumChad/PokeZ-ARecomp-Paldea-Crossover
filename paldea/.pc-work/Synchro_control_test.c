#include "Synchro_control.h"
#include <assert.h>

int main(void) {
    SynchroControl state = {0};

    /* Hold Up to send out a Pokémon. Continued hold cannot activate Synchro. */
    assert(!synchro_control_update(&state, 0, 0, true, true, true, false, false));
    assert(!synchro_control_update(&state, 600, 42, true, true, true, false, false));
    assert(!synchro_control_update(&state, 610, 42, false, true, true, false, false));
    assert(!synchro_control_update(&state, 620, 42, true, true, true, false, false));
    assert(!synchro_control_update(&state, 1119, 42, true, true, true, false, false));
    assert(synchro_control_update(&state, 1120, 42, true, true, true, false, false));
    assert(synchro_control_update(&state, 1700, 42, true, true, true, false, false));

    /* A trainer battle cancels immediately, even in the same wild field. */
    assert(!synchro_control_update(&state, 1710, 42, true, true, true, true, false));
    assert(!synchro_control_update(&state, 2300, 42, true, true, true, false, false));
    assert(!synchro_control_update(&state, 2310, 42, false, true, true, false, false));
    assert(!synchro_control_update(&state, 2320, 42, true, true, true, false, false));
    assert(synchro_control_update(&state, 2820, 42, true, true, true, false, false));
    assert(!synchro_control_update(&state, 2830, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 3500, 43, true, true, true, false, false));

    /* Unlock or field admission mid-hold still requires an Up release. */
    assert(!synchro_control_update(&state, 3510, 43, false, false, false, false, false));
    assert(!synchro_control_update(&state, 3520, 43, true, false, false, false, false));
    assert(!synchro_control_update(&state, 4120, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 4130, 43, false, true, true, false, false));
    assert(!synchro_control_update(&state, 4140, 43, true, true, true, false, false));
    assert(synchro_control_update(&state, 4640, 43, true, true, true, false, false));

    /* Up stays active. Down exits immediately and blocks re-entry until a fresh hold. */
    assert(synchro_control_update(&state, 4650, 43, false, true, true, false, false));
    assert(synchro_control_update(&state, 4660, 43, true, true, true, false, false));
    assert(synchro_control_update(&state, 5160, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 5161, 43, true, true, true, false, true));
    assert(!synchro_control_update(&state, 5162, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 5170, 43, false, true, false, false, false));
    assert(!synchro_control_update(&state, 5180, 43, true, true, false, false, false));
    assert(!synchro_control_update(&state, 5780, 43, true, true, false, false, false));

    /* Up never activates during a trainer battle, even if held past its end. */
    assert(!synchro_control_update(&state, 5790, 43, false, true, true, true, false));
    assert(!synchro_control_update(&state, 5800, 43, true, true, true, true, false));
    assert(!synchro_control_update(&state, 6500, 43, true, true, true, true, false));
    assert(!synchro_control_update(&state, 7100, 43, true, true, true, false, false));

    /* A tap cannot activate and two taps cannot add up to a hold. */
    assert(!synchro_control_update(&state, 7110, 43, false, true, true, false, false));
    assert(!synchro_control_update(&state, 7120, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 7490, 43, false, true, true, false, false));
    assert(!synchro_control_update(&state, 7500, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 7870, 43, false, true, true, false, false));
    /* Down takes priority over an Up hold on the activation sample. */
    assert(!synchro_control_update(&state, 8000, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 8500, 43, true, true, true, false, true));
    assert(!synchro_control_update(&state, 9100, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 9110, 43, false, true, true, false, false));
    assert(!synchro_control_update(&state, 9120, 43, true, true, true, false, false));
    assert(synchro_control_update(&state, 9620, 43, true, true, true, false, false));
    assert(!synchro_control_update(&state, 9621, 43, false, true, true, false, true));
    return 0;
}
