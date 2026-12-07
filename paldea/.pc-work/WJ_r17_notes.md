# WJ round 17 (2026-12-04, static; progress D:/Games/Paldea/temp/progress-WJ17.txt)

## 1. Proof: a port Pokémon by data on za-mh-75 (not queued)
- **Spec:** `.pc-work/WJ_vhn-170wj-spec.json`, plan `.pc-work/WJ_vhn-170wj.json`. It is a clone of vhn-104zd (snap 84f11e411e, overlay vhn-g-84f11e411e, seed xt-noon-1030-01, `VP_TEST_HOST=za-mh-75`), with xr-zoo/xr-first-areas dropped and `wj-gift-proof-01` added last.
- **Checks:** BF lint `--deep` OK, `VY_refgate` OK, `run2.py --preflight` → `preflight ok vhn-g-84f11e411e`.
- **Layer:** `WJ_gift_proof.py` → `private/wj-gift-proof-01`. It changes three members:
  - `trigger_sub_0004`: stock plus one kind-1 row `[QUEST_4 == 255]` on `npc_sub004_001`, ahead of the stock 255 row (QUEST_4 = 255 in this seed too) → command 10 `[wj_addpoke_common_0065_hono, NONE, NONE, NONE, NONE]`;
  - `pokemon_data`: **ek5's** mounted table plus that row (round trip OK);
  - the jump table: xt-qa-row-01's table, with its QA row retargeted to `t1` at the a16c landing (-300.25, 1.38, -669.77). The input is the stack's two-Down travel.
- **Species:** Fuecoco 909 Lv5. The VH runner injects Sprigatito into party slot 1, so a 909 in the party can only be the gift.
- **Input:** talk taps 9200-9620 (a16c), then B taps 9720-10560 (advance; B declines a nickname prompt), X at 10700 (party), and a second travel at 11200 only to get an autosave.
- **Pass:**
  - `VQ_party.py vhn-170wj` lists species 909 Lv5 in the saved party;
  - the frames from 9720 to 10560 show the "received" message, and frame 10850 shows the party.
- **Risks:**
  - the VH overlay's own `npc_talk_data` / `trigger_map_t2` might hide or override the sub004 NPC;
  - the game might not autosave after the second travel. In that case the party is visible only in frame 10850.
- **How to tell if the 4 unnamed params are wrong** (`OT npc`, `OT id`, `nickname`, `met`; `NONE` = player OT, no nickname, no met map):
  - OT/ID: diff the saved Fuecoco's OT-name and TID/SID bytes against the injected Sprigatito's in the same save. They must be equal; if not, `NONE` did not mean "player". A Summary frame showing another OT name or ID No. says the same.
  - Nickname: a name other than "Fuecoco" in the party or Summary frame.
  - Met: a blank, garbled or crashing Summary memo means `NONE` is not a valid met map. Stock self-gifts always name a `MAPNAME_*`.
  - All of these failing modes are also what `MAPNAME_LUMIOSE` (the stock starter award) would fix: a one-word twin.

## 2. Gifts as data: `WJ_gifts04.py` → `private/wj-gifts-04` (unmounted; check OK)
- **What it is:**
  - one `pokemon_data` table: ek5's, plus 11 gift rows and 30 trade rows. Values are Compass `source_parameters`; Z-A species and form come from BJ's mapping. It round-trips.
  - `rows.json` holds the talk rows: precondition + `WJ_GIFT_<KEY>_GOT` off → `10 add`, `8 set GOT`. The starters are also gated on `WJ_WORK_STARTER_CHOICE` = 1/2/3.
- **Givers, read from Violet scenes:**

| Giver | SV source | Port position |
|---|---|---|
| Clavell (3 starters) | `common_0060_main` | p1_wrlv (2305.2, 50.885, -743.8), yaw -1.309, pack `tr0080_principal-tr0080_00` |
| Perrin (Hisuian Growlithe) | `s1_side02_0060_pre_start` | p1_dlc1 (1091.7, 110.0, -512.6), pack `tr1020_camera-tr1020_00` |
| Jacq (3 eggs) | `s1_sub_001_always` | p1_dlc1 (1272.6, 109.3, -478.2), pack `tr0140_tecology-tr0140_00` |
| Salvatore (Galarian Meowth) | — | not placed again: a branch on XB15's `npc_xb15_staff_07` (event_kizuna_language_teacher), XB15's Jacq-reward pattern |

- **Open:**
  - Munchlax: no `s1_main_0160` event scene;
  - the legends: the finale event has no giver; they need a kind-10 event row;
  - who writes the starter choice;
  - eggs: data gives a hatched Lv1;
  - Paldea `MAPNAME_*`.

## 3. Trades as data (same stage); table `D:/Games/Paldea/temp/wj/trades-33.tsv`
- **Town traders:** 3, from `world_npc` c02/c03/t03 `_poke_trade_npc` (DT `humans()`: position, yaw, SV bubble lines `pop_sub_044*`). Gate: `have_pokemon_whole_condition` op5 [asked species, 1]:
  - Cortondo: Flabébé → Snom;
  - Cascarrafa: Wooper-1 → Wooper;
  - Levincia: Pincurchin → Haunter.
- **League Club guests:** 30, room a_sch_2_clubroom → p1_ebcl.
  - SV stands guests on ScenePoints `npc_pos_A1..K2`, 10 room-local points; the coordinates are in `rows.json`. SV's script picks the guest-to-point assignment (open).
  - Guests take any Pokémon, so the only gate is the GOT flag.
  - Three guests have no row: 917-1, 194-1 and 128-1 have no slot in the default W12 pin.
- **Per the lead's ruling,** the asked-for Pokémon stays with the player.
- **Open:**
  - the OT/nickname label bank: SV's `nicknameLabel` / `parentNameLabel` hashes need Z-A labels, so the params stay `NONE`;
  - the item 50 on the Cascarrafa Wooper (no item remap);
  - the full trade dialogue: `sub_044` script text. Only the popup lines are carried.
- **Checked:** BJ's Z-A slots are SV dev ids, and the W12 pin uses the same numbers (955 = Pawmo, 793 = Poltchageist).

## 4. Meowstic: `D:/Games/Paldea/temp/wj/request-port-meowstic.md`
- Z-A personal holds 678-0..3: 2 and 3 are Mega Meowstic. Neither W12 pin adds a form.
- **Compass 678-2 → 678-4**, and the form count goes to 5. The request lists everything the port helper writes.
- Open: what Compass's 678-2 actually is. There is no `pm0678` in the Compass zip, and no wild row in the three tables.

## 5. Coverage 14 / 21
- **21 spawns without a line → fixed in `wj-habitat-time-03`** (`WJ_habitat_extra.py`, on time-02). All 21 get a line copied from an existing CT line, in all 11 languages; no new strings. The source line is picked by:
  - **town spawns:** the town that lists the species most in `xt/city2-*.tsv`. Mesagoza dominates: 14 of 21 say "Near South Province (Area Three), Mesagoza";
  - **fixed symbols:** the 5 nearest other SV fixed symbols;
  - **Compass rows:** their areas.
- One donor line reads "Naranja Academy" in Violet (Magnezone), which is CT's text. Not fixed here.
- **14 lines without a spawn → appended to `xt-request-water-spawns.md` §3.**
  - 8 are the water rule: Dratini, Surskit, Barboach, Whiscash, Basculin ×3, Dondozo;
  - 5 are the named-location join: Toedscruel, Cacnea, Sandile, Krokorok, Cryogonal;
  - Maushold-1 is evolution-only and needs no spawn.

## 6. `D:/Games/Paldea/temp/wj/obtainability.md` rewritten
- **Staged, not playable:** the default build mounts no SV wild/fixed encounters, gifts or trades.
- Per source, it says what makes it playable.
