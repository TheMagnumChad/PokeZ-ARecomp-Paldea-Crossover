# WJ r23 notes (2026-12-04, static only)

## 1. All-versions dex habitat (WJ_ct_allver.py, a twin of CT_dex_distribution; CT's file is unchanged)
- I measured SV's distribution records (cached in temp/wj/r23/dist-*.pkl):
  - **Compass** has 0 edition-only records in all 3 regions. CT's edition gate drops nothing there, and the av stage is
    byte-equal to CT's compass seal.
  - **Stock** Violet drops 13 Paldea, 2 Kitakami and 2 Blueberry Scarlet-only keys.
- Stages: chatgpt/CT/w17-sv-pokedex-03-violet-{stock,compass}-projection-03av-seal-01 (gate only) and
  `-03avn-` (gate plus National-only rows, see 2).
- Gained on a Violet copy (stock profile):
  - Paldea: Tauros 128-2, Larvitar, Pupitar, Drifloon, Drifblim, Stunky, Skuntank, Deino, Zweilous, Skrelp, Dragalge,
    Oranguru, Stonjourner;
  - Kitakami: Gligar 207, Cramorant 845;
  - Blueberry: Alolan Vulpix 37-1, Cranidos 408.
- Gained on a Scarlet copy (from the same data, not built: there is no Scarlet copy): Tauros 128-3, Misdreavus,
  Mismagius, Gulpin, Swalot, Bagon, Shelgon, Clauncher, Clawitzer, Passimian, Eiscue, Dreepy, Drakloak.
- XT check (temp/wj/r23/xt_check.py): every one of the 26 Paldea exclusives has spawn rows in xt-wild-paldea-03c
  plus xt-city-spawns-06.
  - xt-wild-paldea-04 / xt-town-o-06k2 are not staged yet.
  - Compass habitat species with no XT spawn row: Surskit, Cacnea, Barboach, Whiscash, Basculin, Maushold, Toedscruel
    (question for XT).

## 2. The "4 of 85" in r22 was a wrong measure
- Dragonite 149, Spiritomb 442, Garchomp 445 and Maushold 946-1 have dex habitat lines (from fixed-encounter spots).
  They only lack the day/night line, which WJ adds from wild spawn rows; they have none.
- The real gap was 2 Compass-added keys with no line at all: Perrserker 863 and Sneasler 903.
  - Both are Paldea wild spawns under Compass (2 rows each).
  - Neither is in an SV regional dex or Z-A's dex, so w17/dex-plan-01 has no row and CT skipped them.
  - Both are in our National view (slots 863 and 903).
- Fix (data): `WJ_ct_allver.py stage <profile> --national` gives them a plan row at their National slot.
  - The 03avn compass stage has 840 lines (CT's has 838).
  - English: "Near North Province (Area One)" and "Near Montenevera, Glaseado Mountain".
- Obstagoon 862 has no distribution record, so it gets no line.

## 3. Install step ct-habitat
- WJ_ct_habitat_step.py runs through WJ_player_steps.py step `ct-habitat` (`--profile {profile}`).
  - `check` rebuilds into temp/wj/ct-step/<profile>/ and byte-compares with the staged 03avn seal.
  - stock and compass are both equal (25 files each).
- WJ_player_steps now maps WJ's habitat input to `{ws}…-{profile}-projection-03avn-seal-01` for player copies and
  non-Compass profiles. The retained fixture (compass) still reads projection-03, so queued runs are unchanged.
- Backup: temp/wj/WJ_player_steps.r23bak.py. Step proposal: temp/wj/r23/ct-habitat-step.json.
- Not done: a fixture wj-habitat layer on 03avn (that needs a new label, e.g. wj-habitat-time-05; lead's call).

## 4. Far screen trigger: see temp/wj/map/vx-far-zoom.md "Switch point"
- Right stick vertical. Zoom-out steps 1 → 0 → -1 → -2, and -2 is the bird-eye overview
  (main.blua /29836/1, /29854, /29862).
- Scales: -2 0.25/0.55, -1 0.3/0.6, 0 0.7/1.1, 1 1.3/1.7.

## 5. temp/wj/map/note-wa-v3.md (v3 file, y = 600 + 3000v, far image unchanged)

## mh-79b
- temp/wj/map/wj-map-pal-view-a01-spec.json uses VP_TEST_HOST za-mh-79b, WJ_MAP_HOST_PIN mh-79b and WJ_MAP_ATLAS world.
- BF_spec_lint: OK.
