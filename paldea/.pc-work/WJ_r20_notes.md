# WJ round 20 (2026-12-04, static; progress D:/Games/Paldea/temp/progress-WJ20.txt)
1. Habitat twin wj-dex-09 (not queued): WJ_wj-dex-09.json / -spec.json; runner WJ_run_hab.py (new; WJ_run.py untouched since wj-dex-08 is queued on it).
   Key allowed: ct-habitat is an mh-75 module with envs ('LARECOMP_W17_HABITAT',) - no request file needed.
   Mounts wj-habitat-time-02's distribution bin + wj-habitat-time-04's pokedex bank (asserted superset of the order bank, 11 languages).
   Lint OK; WJ_run_hab check passed (18 captures, stop 13910, host 6a3321e2...).
   VY_refgate is VH-only (KeyError VH_EXTRA) for WJ_run specs, also for wj-dex-08 (r19 "refgate OK" was the lint's line: wrong).
   Substitute: the overlay holds 134 files, only .dat/.tbl/.bin, no model/scene file a reference gate scans.
   Extra frames: 8100 Sprigatito habitat, 10650 Wooper habitat (others shifted ~600; see spec purpose).
2. Reading guide D:/Games/Paldea/temp/wj/reading-queued.md (170wj, wj-dex-08, wj-dex-09).
3. side-content.tsv: 11 rows verified from main.blua ids (gate column), Mochi Mayhem not found; Snacksworth is 36 legends; club has 31 guests.
