"""W9 (Claude-3): shared real-time boss-fight input for every W9 fight spec (wild zone and story Absol).

Why the first fight input failed (TR-W9-WZF / WZY, 2026-11-29): ZL was pressed once and held for
3400 frames. The lock-on HUD (lead portrait, HP, four-move diamond) never appeared in any frame,
so no move was ever issued and the boss KO'd the trainer. The press landed while the trainer was
being hit (WZY f6000 Flamethrower) or before the boss was on screen (WZF f6000), and holding ZL does
not re-acquire a target.

What the passing runs show about Z-A's real-time battle controls:
- No separate send-out button. The lead partner is already out; a fresh ZL press with a target in
  view locks on and shows the move diamond (w9-wz-boss-01 f3470: Floette's Light of Ruin = X,
  Giga Drain = Y, Solar Beam = A, Protect = B). While ZL is held, Y/X/A/B issue the four moves.
- Lock is re-acquired by releasing and pressing ZL again (stock-royale-trainer-relock-01:
  ZL 5800/7040/8250 each followed by X/Y; the HUD is back at f8320). Moves landed at 200-360
  frame spacing there (cooldowns), so presses closer than ~70 frames are wasted.
- ZL held + ZR throws a Poke Ball at the target (w9-wz-boss-01 Fletchling catch, f3478).
- After the lead faints the game shows SWITCH; the next party member comes out (relock f9200).
So the fix is short ZL cycles: fresh ZL, three or four spaced moves, release, back off and roll
(B with ZL released is the dodge), repeat. Nothing here launches anything.
"""


def press(frame, button, hold=10):
    return f'{frame}:{button}:{hold}'


CYCLE = 380          # one lock-on cycle
HOLD = 290           # ZL hold inside a cycle
MOVES = ((30, 'Y'), (100, 'X'), (170, 'A'), (240, 'Y'))   # four spaced move presses per cycle


def fight_block(start, cycles, protect_every=2, mega_from=None, dodge='B'):
    """Lock-on cycles from `start`. Every `protect_every`-th cycle the last move is B (Protect on the
    lead; a move slot on other leads). From cycle `mega_from` on, RSTICK (right-stick click, the
    scripted name in runtime/hle/input.c) is pressed at +270 while ZL is still held: the story Absol
    fight tells the player to "Use Stick_R_Push to have Lucario Mega Evolve" once the Mega gauge is
    full (Ev_m03_3005). Unproven as a scripted input in battle; harmless when the gauge is not full.
    dodge: the button pressed after ZL is released. The story Absol fight's own hint (stock-03 f16810,
    Emma: "Watch out for that move! Use Y if things are looking dangerous.") says Y; WZ specs keep B.
    Returns (inputs, captures, end_frame)."""
    inputs, captures = [], []
    for i in range(cycles):
        c = start + i * CYCLE
        inputs.append(press(c, 'ZL', HOLD))
        for off, button in MOVES:
            if off == MOVES[-1][0] and protect_every and i % protect_every == protect_every - 1:
                button = 'B'
            inputs.append(press(c + off, button))
        if mega_from is not None and i >= mega_from:
            inputs.append(press(c + 270, 'RSTICK', 6))
        # released: back away from the boss and dodge-roll (B without ZL)
        inputs.append(press(c + HOLD + 10, 'STICK_DOWN', 45))
        inputs.append(press(c + HOLD + 20, dodge))
        captures += [c + 60, c + 200, c + HOLD + 40]
    return inputs, captures, start + cycles * CYCLE


# Story Rogue Mega fight (w9-absol-stock-04, 2026-11-30, all 18 frames read):
# - Lock-on and moves WORK: f10620 shows the move diamond (X Aura Sphere top, Y Rock Smash left,
#   A Bullet Punch right, B Protect bottom) and Lucario at Absol's feet; the Mega gauge (R-stick ring,
#   bottom right) had a cyan sliver by f10620 and a larger arc by f11380. The boss bar stayed full
#   (a Rogue Mega is hard to damage until your own Mega).
# - The TRAINER fell, not Lucario (69/85 at f11380): red danger vignette at f11380 while the trainer ran
#   toward the camera (STICK_DOWN 45 every cycle), away from Lucario and still in Air Slash's path;
#   black screen by f11760. STICK_DOWN also cost gauge (it fills faster when you stand by your Pokemon).
# - Loss flow: "Will you attempt the battle again?" -> choice "Restart battle" / "I need help".
#   The cursor starts on Restart battle: at the 3rd question (after f16190) only A was pressed and the
#   fight restarted (f16690 black, f16890 Absol back in its pre-Mega intro). The 1st and 2nd answers were
#   "I need help" because STICK_DOWN (f12320, f14980) moved the cursor down before an A; "I need help"
#   shows three tips ("If you are struggling...", "Once you've collected enough Mega Power, press R down
#   firmly...", "If you see Absol start to gather power, get away from it in a hurry and be ready to
#   dodge.") and asks again (f14630). B (cancel) is also unsafe on a choice.
# - ZR in the fight shows "Not now! Focus on the opponent before you!" (harmless).
# So the story block uses only menu-safe inputs: ZL, X, Y, A, ZR, RSTICK, STICK_LEFT/RIGHT, and
# STICK_UP only as pairs of short taps (an even count lands back on Restart whether or not the list wraps;
# 8-frame taps are under any auto-repeat delay). No STICK_DOWN, no B. Every A doubles as "advance /
# confirm Restart"; the ZR after each release also pages the tutorial card if a restart replays it.
STORY_CYCLE = 380
STORY_HOLD = 280
STORY_MOVES = ((40, 'X'), (110, 'Y'), (180, 'A'), (250, 'X'))   # Aura Sphere, Rock Smash, Bullet Punch


def story_fight_block(start, cycles, mega_from=1, approach_taps=2):
    """Rogue Mega story fight, one lock-on cycle per STORY_CYCLE frames:
    +0 ZL held STORY_HOLD; +4.. approach_taps pairs of STICK_UP 8 (walk toward the target, i.e. stay by
    Lucario, which fights at the boss's feet); X/Y/A/X spaced 70 apart (cooldowns); RSTICK at +265 and,
    after release, +370 from cycle `mega_from` on (Mega Evolve when the gauge is full; harmless before).
    Released: Y dodge-roll with STICK_LEFT/RIGHT alternating (sideways out of Air Slash's line, no
    retreat), ZR (card pager / no-op), A twice (advance dialogue; confirms Restart on a loss).
    Returns (inputs, captures, end_frame); captures are cycle starts + 120 (lock-on HUD)."""
    inputs, captures = [], []
    for i in range(cycles):
        c = start + i * STORY_CYCLE
        inputs.append(press(c, 'ZL', STORY_HOLD))
        for k in range(2 * approach_taps):
            inputs.append(press(c + 4 + k * 14, 'STICK_UP', 8))
        for off, button in STORY_MOVES:
            inputs.append(press(c + off, button))
        if i >= mega_from:
            inputs.append(press(c + 265, 'RSTICK', 6))
        side = 'STICK_LEFT' if i % 2 == 0 else 'STICK_RIGHT'
        inputs.append(press(c + STORY_HOLD + 6, side, 30))
        inputs.append(press(c + STORY_HOLD + 12, 'Y'))          # dodge (Emma: "Use Y if ... dangerous")
        inputs.append(press(c + STORY_HOLD + 50, 'ZR'))
        inputs.append(press(c + STORY_HOLD + 65, 'A'))
        if i >= mega_from:
            inputs.append(press(c + STORY_HOLD + 80, 'RSTICK', 6))
        inputs.append(press(c + STORY_HOLD + 95, 'A'))
        captures.append(c + 120)
    _menu_safe(inputs)
    return inputs, captures, start + cycles * STORY_CYCLE


MENU_SAFE = {'ZL', 'ZR', 'X', 'Y', 'A', 'RSTICK', 'STICK_LEFT', 'STICK_RIGHT', 'STICK_UP'}


def _menu_safe(inputs):
    names = [x.split(':')[1] for x in inputs]
    assert set(names) <= MENU_SAFE, set(names) - MENU_SAFE
    assert names.count('STICK_UP') % 2 == 0
    return inputs


def catch_block(start):
    """Lock on and throw two balls (only catches if the boss is down)."""
    return ([press(start, 'ZL', 400), press(start + 60, 'ZR', 24), press(start + 260, 'ZR', 24)],
            [start + 120, start + 320], start + 420)


# Story fight -06 (w9-absol-stock-05, 2026-11-30, all 18 frames read):
# - Only the FIRST lock-on held. f10020/f10120: move diamond, "Lucario used Aura Sphere!", super effective.
#   From f10500 on no frame shows the diamond: every later ZL press locked nothing. After cycle 0's release
#   (STICK_LEFT + Y roll, ZR, A, RSTICK, A) the camera faced away from Absol (f10500: Absol at the right
#   edge; f11260-f13920: the trainer runs at the empty arena wall with Absol off screen), so each new ZL had
#   no target in view and the STICK_UP taps carried the trainer further away. stock-04 shows the same: the
#   diamond only at its first lock (f10620).
# - What hit the trainer: Air Slash (f11845 knocked flat, "Absol used Air Slash!"), then Absol's charged
#   attack (f13745 knocked flat again; Emma "I can feel a tremendous power... Quick! Get away from Absol!"
#   at f13745/f13920). KO about f14100-14600; "Will you attempt the batt[le again?]" at f14680.
# - Lucario 85 -> 79 (f10500) -> 68 -> 64 -> 59 -> 53 -> 48 (Slash, "Lucario flinched!"). Boss bar at about
#   98 % all fight. Mega gauge: the same thin cyan arc from f10120 to f13920, never full; RSTICK never Mega
#   Evolved (the orbs spill at the boss and the trainer was never near it).
# - Restart WORKED (A only, cursor on Restart): f15060 Rogue sky scene, f15470 Absol's Rogue Mega orb,
#   f16070/f16570 the Ev_m03_3005 lines again (Emma "When you attack... orbs of Mega Power will spill out",
#   AZ "...Use R to have Lucario Mega Evolve"). A restart replays about 1900+ frames of intro.
# So -06 never gives up the lock: ZL is held for a whole SEGMENT, released for 8 frames and pressed again
# with the camera still on Absol. No rolls (Y under ZL is a move, and the roll is what turned the camera).
# Under lock the camera looks at Absol, so STICK_LEFT/RIGHT strafes perpendicular to Absol's line (Air
# Slash's path) and STICK_UP closes in on the boss (orbs spill there; Lucario fights between). With the QA
# aid (W9_qa_aid.py) the trainer takes no damage; without it this is still the safer input.
SEGMENT = 600
SEG_MOVES = ((40, 'X'), (110, 'A'), (180, 'X'), (250, 'Y'), (320, 'X'), (390, 'A'), (460, 'X'), (530, 'Y'))
SEG_MEGA = (150, 290, 430, 570)       # RSTICK under lock (Mega Evolve when the gauge is full)
SEG_UP = tuple(4 + 14 * k for k in range(6))       # three STICK_UP pairs before the first A (+110)
SEG_STRAFE = ((60, 'STICK_LEFT'), (200, 'STICK_RIGHT'), (340, 'STICK_RIGHT'), (480, 'STICK_LEFT'))


def story_fight_block6(start, segments):
    """Returns (inputs, end_frame). Menu-safe like story_fight_block, plus: every A lands after an even
    number of STICK_UP presses and while no STICK_UP is down (Restart stays selected on a loss)."""
    inputs = []
    for i in range(segments):
        s = start + i * SEGMENT
        inputs.append(press(s, 'ZL', SEGMENT - 8))
        inputs += [press(s + off, 'STICK_UP', 8) for off in SEG_UP]
        inputs += [press(s + off, b) for off, b in SEG_MOVES]
        inputs += [press(s + off, 'RSTICK', 6) for off in SEG_MEGA]
        inputs += [press(s + off, side, 24) for off, side in SEG_STRAFE]
        inputs.append(press(s + SEGMENT - 6, 'ZR', 4))   # ZL released: pages the card after a restart
    _menu_safe(inputs)
    _a_after_even_up(inputs)
    return inputs, start + segments * SEGMENT


# -07 (w9-absol-qa-06, 2026-11-30): with the aid the lock held (f12370 move diamond, Rock Smash, Lucario 76/85,
# boss bar at half and yellow), and moves no longer hurt the trainer (battle_player_damage.bin was read from the
# mod, 548 bytes). The KO came from Absol's charged attack: Emma "I've got a bad feeling... ready to dodge with Y!"
# at f12370, trainer down at Absol's feet at f12820, "Will you attempt the battle aga[in]" at f13270, tips by
# f14620. That attack does not go through the wazaDamage table, so the aid cannot zero it; the input has to
# leave. The run is deterministic (stock-04/help-05 replayed the same frames), so -07 keeps -06's input to
# f12400 and then runs straight back from Absol (away along the lock axis, camera unchanged), rolls, and
# returns on the same axis before re-locking.
EVADE_LEN = 750


def evade_block(start):
    """Leave Absol's charged attack: ZL is already released. STICK_DOWN (straight away, toward the camera)
    for 240 frames with a roll, three more rolls, then STICK_UP for 240 frames back. Ends at start + 750.
    STICK_DOWN is menu-unsafe, so it must end well before any loss menu (asserted by the caller)."""
    inputs = [press(start, 'STICK_DOWN', 240), press(start + 10, 'Y', 8)]
    inputs += [press(start + off, 'Y', 8) for off in (250, 330, 410)]
    inputs.append(press(start + 500, 'STICK_UP', 240))
    return inputs, start + EVADE_LEN


def _a_after_even_up(inputs):
    ups = sorted((int(f), int(f) + int(h)) for f, b, h in (x.split(':') for x in inputs) if b == 'STICK_UP')
    for f, b, _ in (x.split(':') for x in inputs):
        if b == 'A':
            f = int(f)
            assert sum(u < f for u, _ in ups) % 2 == 0 and not any(u <= f < e for u, e in ups), f
