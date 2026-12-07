# DK · Victory Road trainer battles

Both profiles of [w6t-league-01](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DK/release/w6t-league-01) passed static readback. Each has eight gym leaders, the Elite Four, Geeta and champion-battle Nemona. The gym placements follow each exterior door's rotated return offset. The six League placements use the ground-level `mp_poke_league` entrance. All fourteen use W6T model substitutes, stock spawner glue, nine transform groups and individual single-battle courts.

**Teams.** The stock release contains 16 complete team rows. Compass has 48. All retain their source slot order, species, forms, levels and explicit move IDs. The selected default is Compass option 1 and Nemona's `kusa` team. The private mount accepts `option` (1, 2, 3) and `nemona_team` (kusa, hono, mizu). Those are fixed replay choices. Automatic selection from the player's starter and Compass difficulty remains open.

**Progress.** Each gym requires the preceding badge count in level order. A prior win or existing badge closes that gym. Each Elite Four member requires all eight badges. Geeta requires all four Elite Four wins and Nemona requires Geeta. First-victory triggers preserve the SV money rate, write the encounter win, set the DD gym badge or DG champion mirror, and request the gym's W19 TM. Specific talk and victory rows precede stock wildcard rows.

**Native qualification.** [Katy replay spec](DK_katy_cortondo_01-spec.json) passed BF lint with 18 captures, stop frame 17200 and 2400 seconds. The lead runner uses a private copy of Lumiose Open, hard-links read-only world assets, challenges Katy, retries talk, then saves. It checks the authenticated save for the new trainer win, Bug Badge, exactly one Pounce TM and increased money. Screenshots are needed to verify the battle presentation and repeat interaction. The W12 `-03b` build receipt was absent at handoff. The W6T form stack also calls for W16 v6 and lead qualification. No DK native result exists.

**Unverified mechanics.** Moves-03 lacks an active implementation for three distinct stock move IDs and nineteen distinct Compass move IDs across all variants. The private manifest records each affected party slot. Each source `changeGem` and member gem type is retained. W9T still needs an opponent-side activation at the designated ace and a live battle check. The Pounce and Ice Spinner gifts use new W19 item names; native command 25 resolution of these operands is unverified. The six remaining gifts use stock item symbols. Prize money, TM delivery, teaching and Tera have separate evidence requirements.

**Static checks.** Both profile fixtures decoded the staged trainer and battle binaries, compared the teams to the source, read all spawners and their transforms, and tested every badge combination. They also verified the one-shot win wiring and zero starting Katy win, Bug Badge and TM in the private replay seed. The replay loader verifies the stage manifest and inherited file hashes before replacing QA-owned copies. [Builder](DK_league.py) · [Fixture](DK_fixture.py) · [Replay runner](DK_run.py)

Active stock manifest SHA-256 `dc93aaaaf55675392e905684d58d2e5815e70d1605ac514791a33bcbf7796286`. Active Compass manifest SHA-256 `a095b208b71272f3da25cacce931ae3c69fe0d72fff69a5677294106cfc2d2b2`. Earlier snapshots in the private DK directory are superseded. Only the `release` manifests match this handoff.

## Checkpoint history
Claimed for static work. Claude owns native staging qualification and replay. This layer targets outdoor approaches in `p1_wrld` while the gym and League interiors remain stubs.
Restart confirmed the DK assignment and static-only window. Private intermediate files use private/chatgpt/DK.
Located the BZ source inventory with all eight exterior gym doors and the W6T transform/scene/table writer. Checking stage dependencies and League HQ placement.
Confirmed BZ mp_poke_league at ground level (separate rooftop marker), 16 stock team rows and 48 Compass option rows across the 14 roles. W19 maps all eight TMs; two use new item IDs. moves-03 has inactive source moves, which must be reported explicitly.
Implemented the data writer, role variants, door-relative placements, one-shot victory grants, and badge and League gates. Static stage validation underway.
Both private stage profiles built successfully. Stock has 14 actors and 16 complete trainer rows. Compass has 14 actors and 48 complete trainer rows. Lead replay needs DI/W12 -03b; its private build receipt is currently absent.
Static trigger readback found the stock wildcard before the initial DK talk rows. The corrected profiles are published under DK/talk-priority/w6t-league-01, preserving the original private builds. All four E4 gates use the eight badge flags.
Added a lead-runner layer for the two sealed profiles. It selects stored team variants, mounts moves-03 and W19, and checks the saved Katy win, badge, TM quantity and money after battle.
The stock Katy spec passed BF_spec_lint with 18 captures, stop 17200, timeout 2400, private seed and linked world assets. The seed initially has no trainer win, Bug Badge or Pounce TM.

Final release also orders DK wins before the seven stock phase-dependent victory wildcards. Existing badge saves suppress first-clear gifts. Both final fixtures and the pinned replay lint passed.
Final dependency check validated 1,341 W20 members and all three W19 manifest entries. Stock and Compass fixtures and BF lint passed again.
