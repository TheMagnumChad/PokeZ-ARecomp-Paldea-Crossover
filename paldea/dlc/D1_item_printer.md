# D1 Feature Spec — The Item Printer

## 1. Overview & Unlock
- **Location**: League Club Room (`p1_b2_club`, Science Club kiosk).
- **Unlock**: Purchase `ReleaseItemMachine` on the League Club PC board for `200 BP` (see [D1_league_club_room.md](D1_league_club_room.md)).
- **Reader script**: [readers/d1_item_printer_reader.py](readers/d1_item_printer_reader.py)

## 2. SV Source Tables Read Dynamically
All 5 tables live in pack `arc/worlddatauiitem_machinelottery_ratelottery_rate_array.bin.trpak`:
- `world/data/ui/item_machine/base_param/base_param_array.bin` (`BaseParamArray`)
- `world/data/ui/item_machine/lottery_rate/lottery_rate_array.bin` (`LotteryTableArray`)
- `world/data/ui/item_machine/effect_table/effect_table_array.bin` (`EffectTableArray`)
- `world/data/ui/item_machine/item_table/item_table_array.bin` (`ItemMachineItemTableArray`, 131 rows)
- `world/data/ui/item_machine/special_item_table/special_item_table_array.bin` (`ItemMachineSpecialTableArray`, 25 Poké Ball rows)

## 3. Core Rules, Tiers & Odds (Read from Violet 4.0.0)
- **Base cost per print**: `NeedLotteryBP = 5` BP + Pokémon TM materials totaling `MaterialPointPercent = 30%` gauge (1×, 5×, or 10× batch prints).
- **4 Printer Tiers** (`NeedRankupInfos` & `RankupBonusInfos`):
  - **Poké Ball** (start): `0%` BP discount (`5 BP`/print), `0%` material bonus.
  - **Great Ball** (unlock at `25` prints + `200 BP`): `20%` BP discount (`4 BP`/print), `+20%` material value; unlocks Double Item Bonus.
  - **Ultra Ball** (unlock at `75` prints + `500 BP`): `40%` BP discount (`3 BP`/print), `+50%` material value; unlocks Poké Ball Lotto.
  - **Master Ball** (unlock at `175` prints + `1000 BP`): `40%` BP discount (`3 BP`/print), `+50%` material value; max bonus odds.
- **Bonus mode trigger & window**:
  - `FluctuationCount = 10` prints remain active once **Double Item Bonus** (2× quantity) or **Poké Ball Lotto** (switches pool to `special_item_table`) triggers.
  - `LotteryTableArray` gives the exact per-tier transition rates (base: `980/1000` normal, `20/1000 = 2.0%` bonus trigger; during Bonus/Special windows, `1000/1000` stays in that mode for the 10-print fluctuation window).
- **Item pools & exact odds** (dynamically parsed by `d1_item_printer_reader.py`):
  - **Regular pool (`item_table`, 131 entries, weight sum = `10,000`)**: 130 always-available rows + 1 story-gated row (`FSYS_CLUB_ITEM_MACHINE_RELEASE_RAINBOW_PIECE` — Stellar Tera Shards, unlocked after `FSYS_SCENARIO_GAME_CLEAR_SU2`). Each row specifies `EmergePercent`, `LotteryItemNumMin..Max`, and `ProductionPriority` (`0..3` visual tier).
  - **Poké Ball Lotto pool (`special_item_table`, 25 entries, weight sum = `10,000`)**: e.g. Master Ball `75/10000` (`0.75%`, qty 1, priority 4), each Apriball / Safari / Sport / Dream / Beast Ball `175/10000` (`1.75%`, qty 1, priority 4), Ultra Ball `205/10000` (`2.05%`, qty 5), Luxury Ball `1000/10000` (`10%`, qty 5), Great/Heal `1250/10000` (`12.5%`, qty 5), Poké/Premier `1500/10000` (`15%`, qty 5).
- **Presentation tier probabilities**: `EffectTableArray` maps `ProductionPriority` (`0..4`) to Default / Gold / Rainbow spark effects (e.g. priority 4 in Poké Ball Lotto rolls `30%` Gold / `70%` Rainbow).

## 4. How the Item Printer Plays in Z-A
- **Stock search result** ([README.md](README.md)): Z-A 2.0.2 has 0 `gacha`/`printer`/`item_machine`/`capsule` packs — no stock item-printer UI. It does have `uidatamsg_itemget` and `sd8010_lotterygate` celebration demos.
- **Z-A implementation**:
  - Talk interaction at the Club Room Science kiosk opens a W25C menu: *Print ×1 / Print ×5 / Print ×10 / Upgrade Machine / Check Tier & Odds*.
  - Material input uses Z-A's stock bag items (or a streamlined BP-only fallback cost when TM materials are absent in Z-A's bag, respecting W19's item table).
  - A small Lua roller reads the exact probabilities generated from `d1_item_printer_reader.py` (using the user's SV tables), tracks total prints, current tier, and remaining `FluctuationCount` in W7 `system_work` keys, and grants each won item via Z-A's stock item-add + `msg_itemget` banner.
  - Any SV-only item not admitted by W19 (e.g. unsupported Tera shards) is either mapped to W19's registered item ID or substituted with an equivalent Z-A sellable/ball entry of identical tier.
