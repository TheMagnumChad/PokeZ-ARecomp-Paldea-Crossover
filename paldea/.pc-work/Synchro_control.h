#ifndef PALDEA_SYNCHRO_CONTROL_H
#define PALDEA_SYNCHRO_CONTROL_H

#include <stdbool.h>
#include <stdint.h>

enum { SYNCHRO_HOLD_MS = 500 };

typedef struct {
    uint64_t active_partner;
    uint64_t hold_partner;
    uint64_t hold_started_ms;
    bool up_was_down;
} SynchroControl;

/* partner is the live deployed actor's full token, or zero during recall,
 * faint, partner replacement or field teardown. Call during blocked contexts
 * too, so an Up press carried across them cannot become a fresh press. */
static inline bool synchro_control_update(SynchroControl *control, uint64_t now_ms,
                                         uint64_t partner, bool up, bool unlocked,
                                         bool wild_field, bool trainer_battle, bool down) {
    const bool pressed = up && !control->up_was_down;
    control->up_was_down = up;

    if (!unlocked || !wild_field || trainer_battle || down)
        partner = 0;
    if (control->active_partner != partner)
        control->active_partner = 0;
    if (pressed) {
        control->hold_partner = partner;
        control->hold_started_ms = now_ms;
    }
    if (!up || control->hold_partner != partner || now_ms < control->hold_started_ms)
        control->hold_partner = 0;

    if (control->hold_partner && now_ms - control->hold_started_ms >= SYNCHRO_HOLD_MS) {
        control->active_partner = partner;
        control->hold_partner = 0;
    }
    return control->active_partner != 0;
}

#endif
