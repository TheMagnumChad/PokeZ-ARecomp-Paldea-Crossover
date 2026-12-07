# XW: stop copying copies, build only final revisions (r20 item 3, static, 2026-12-04)

Measured on the current private root (D:/Games/Paldea/temp/xw/install-sizes.txt, scratch walk by file identity):
the 110 steps' outputs list 43.1 GB but take 34.2 GB on disk. The 8.9 GB difference is ALREADY hard links:
the composed p1_wrlv overlays and W12-02's copy of the -01 Pokemon layer link instead of copying. So item 3 is mostly done
in the generators; what is left is time, not disk:

| step | what is copied / rebuilt | bytes | change | consumers then read |
|---|---|---|---|---|
| w12p-trainer-packs | a staging/QA revision of trainer packs (W21_runtime.NO_RUNTIME_OUTPUT) | 5.08 GB, plan 1,500 s | skipped for players: XW_steps_overlay.json `skip_player` (opt-in XW_BUILD_W12P_TRAINER_PACKS=1) | nothing changes: the handoff already builds its own packs (build_trainer_packs) |
| w12-pokemon (-02) | links the -01 layer, then re-hashes it (copy+hash 14 min measured, mostly forms/icons) | 5.1 GB links | none needed for bytes; the hash is the cost: reuse -01's receipt digests for linked files (same inode = same bytes) | unchanged |
| 18 reference_only steps (superseded revisions) | earlier revisions kept for comparison | not built on owned copies | none: W21 `active()` already skips them for players | unchanged (they read the final revision) |

Item 4 (final revisions only) is therefore already the rule for players; the only non-final step a player still built
was w12p-trainer-packs, now in the overlay. No other plan-file change found: every remaining step writes a distinct
output read by a later step or the handoff (`XW_install_parallel.py check`: 0 overlaps, 0 undeclared reads).
