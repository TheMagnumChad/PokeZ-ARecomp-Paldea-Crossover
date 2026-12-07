# VQ84: promotion order after the mh-75 gate (one step at a time; each through its own gate)

Rules:
- One promotion per step.
- Each step's evidence is a passed run on the build as it stands after the previous step: the WD rule is "no false positives into the shared build".
- Score evidence with `VQ_run_score.py`: arrived, drawn, won, planes ≤ 1.
- **Owner for every step: the lead executes; the helper named for a step prepares it.**

0. **Game library giant-O1** (`private/unified-za-host-02g`: all giant functions at -O1; speeds up every later run).
   - Needs: the 02g build receipt passed, then 122r proved (with 121p/q/122p/q as before/after on base 9787c544e2) and one clean teaser with `LARECOMP_QA_GAMELIB=giant-o1`.
   - **Where "default library" lives today** (four hard-coded copies of unified-za-host-01):
     - `run_unified_za_qa.py:15/177-181` (BUILT, checked against its build-receipt);
     - `VX_shared_build.py:31` GAME_LIB (written into current.json `game_lib`);
     - `za_paldea_launcher_qa.py:56`;
     - the play `.cmd` files (`LARECOMP_GAME_LIB`).
   - **Clean switch:** make current.json `game_lib` the single source.
     1. `MH_module_run.game_library` uses the pin's `game_lib` when no switch is set (same receipt checks).
     2. A WD/VX promotion sets `game_lib` to 02g, with evidence 122r plus the teaser.
     3. `VX_shared_build`, the play `.cmd` files and `za_paldea_launcher_qa` read the pin, not their constant.
     4. Rollback = point the pin back.
   - The player install builds its own library from the user's game, so its library build step needs the same giant -O1 flag (owners XW/VX).

1. **Host mh-75** (default test host).
   - Needs nothing.
   - Evidence: `VQ_go_gate.py` GO on 90h + 90p2, a passed mh-75 boot gate (xp2-boot), and the replay vhn-91w.
   - Command: `WD_promote.py --host za-mh-75 --evidence <boot>,vhn-91w`.
2. **Memory pc6gc** (mod wh-memory: the trowc plus `romfs/app_memory_mb.txt` = 6336).
   - Needs 1, plus the three VQ_patches applied and VX14_wh_memory_manifest.
   - Evidence: vhn-91w (pc6gc, no other switches) passed on mh-75.
   - Command: `VX_wh_memory.py --preset pc6gc … --promote vhn-91w` (VQ_promote_mh75_pc6gb.md steps 4-7).
   - Afterwards specs drop `vq-wh-pc|*` and `LARECOMP_APP_MEMORY_MB`.
3. **Character layer xn-chars-all-03** (composed Nemona and others).
   - Needs 1 and 2, because its runs must show drawn characters, which needs mh-75 + a memory profile.
   - Evidence: 90h5 (Nemona only) and the 41 XN-rewritten specs. At least one passed teaser plus the face frames reviewed by eye (f12400 talk, f15700/f16000).
   - Remove the superseded one-off layers (xn-face-04, xn-vis-01, xn-hair-01, xn-glint-01, xn-eyes-pg02) from specs in the same step.
4. **Pokémon fix layers, first-areas set** (XR: eyes / heads / slots for the starters and first-area species).
   - Needs 3, because the teaser frames judge Pokémon and Nemona together.
   - Evidence: 89h2/89h3/89h4 reviewed (upright Quaxly, head look-at, battle-wait idle), plus one clean teaser with the set mounted.
5. **W12 -03-c candidate, with its four downstream layers in the same step** (they are built against -03-c; promoting part of them breaks the rest).
   - Needs 4: the fix layers patch the same W12 members, so W12 goes after them, re-applied by the W12 rebuild script.
   - Evidence: a teaser plus a wild-area run (94hd4 or 94wg4) with -03-c and all four downstream layers, plus VX_candidates' collision table clean (no refused rows).
6. **Pokémon fix layers, all**.
   - Needs 5.
   - Evidence: the same as 4, across the remaining species in a wild-area run (94hn4).
7. **Trainer packs -04**.
   - Needs 5 and 6: -04 is packed from the fixed folders, so it must post-date them, or XR's finding repeats (packed copies win over the loose fixes).
   - Evidence: the pair 95pc (-02 control) and 95pt (-04) on their packs-on bases (`build_packs_base.sh pc|pt`), with 95pt showing a blue iris + catchlight.
   - Then W12P_DEFAULT moves to -04 (a full base reseal, not a re-key).
8. **Collider layers** (xu-terrain-col-02, xu-stance-ground-02).
   - Needs 1. Independent of 3-7, but goes after them so a collider change can't hide a character result.
   - Evidence: 91xs1 (soles on the court paint after the battle) and one walk run without falling through.
9. **Center services candidate**.
   - Needs 1 and 2. It touches the shared tables (shop/NPC rows), so check VX_candidates' row merge (no refused collisions) against the build as it stands after 8.
   - Evidence: its own service run (talk / heal / shop menus) passed on mh-75.
10. **Terrain v2** (VY: ground tiles, sea, LOD, materials, opaque cliffs, grass cells).
    - Last, and only after the user approves the look.
    - Needs 1, 2 and 8: colliders must match the visible ground.
    - Evidence: 85c2/85c3/86c2 plus a user play session (Play Paldea Teaser.cmd) with a written OK. Its depth-only shadow cost must be read first (83dbg/84dbg), so the GPU budget is known.

Not ordered here: XP/XW host patches (mh-79/80 labels) promote as host steps like 1, each with its own gate pair. The 120 Hz route waits for a GO receipt on mh-80.
