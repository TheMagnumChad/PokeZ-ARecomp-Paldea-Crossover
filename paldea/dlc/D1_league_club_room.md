# D1 Feature Spec — The League Club Room

## 1. Overview & Unlock
- **Location**: Blueberry Academy League Club Room (`p1_b2_club`, already imported by EB with layout `01` furniture, speaker, and door).
- **Unlock**: Automatic after joining the League Club (`sdc02_0089`, `FSYS_UI_BB_SCHOOL_MAP_CLUB_ROOM`); Special Coach invites unlock after `FSYS_SCENARIO_GAME_CLEAR_SU2` (`FSYS_CLUBROOM_PC_COACH`), with Kieran & Carmine joining after `FSYS_SCENARIO_LAST_EPISODE_CLEAR`.
- **Reader script**: [readers/d1_league_club_reader.py](readers/d1_league_club_reader.py)

## 2. SV Source Tables Read Dynamically
All tables live in pack `arc/worlddataclubMissionDifficultyWeightAdvanced.bin.trpak` (plus `trdata_array.bin` for coach battle teams):
- `world/data/club/ClubRoomBoardInfo/ClubRoomBoardInfo_array.bin` (`ClubRoomBoardInfoArray`, 27 PC board upgrades)
- `world/data/club/ClubRoomNpcPairTable/ClubRoomNpcPairTable_array.bin` (`ClubRoomNpcPairTableArray`, 97 pair conversations)
- `world/data/club/ClubNpcRewardList/ClubNpcRewardList_array.bin` (`ClubNpcRewardListArray`, 30 Special Coach first-time rewards)
- `world/data/club/ClubNpcRandomRewardList/ClubNpcRandomRewardList_array.bin` (`ClubNpcRandomRewardListArray`, 14 repeatable random gifts)
- `world/data/club/ClubNpcTradeList/ClubNpcTradeList_array.bin` (`ClubNpcTradeListArray`, 30 Partner-Ribbon Pokémon trades)
- `world/data/club/ClubPairNpcFaceInfo/ClubPairNpcFaceInfo_array.bin` (`ClubPairNpcFaceInfoArray`, 2 facial expression configs)
- `world/data/trainer/trdata/trdata_array.bin`: `su2_bukatu_*` (30 coach rematch teams, Lv80–87) + `shiano` (Director Cyrano Lv86–87).

## 3. Core Rules, Upgrades & Costs (Read from Violet 4.0.0)
- **Club PC Board (27 entries across 7 club categories)**:
  - **Baseball Club (`BASEBALL`)**: `ReleaseThrowForm` (`1 BP`) + 3 throwing-style packs (`150 / 150 / 300 BP`) + repeatable `ChangeForm` (`10 BP`).
  - **Science Club (`SCIENCE`)**: `ReleaseItemMachine` (`200 BP`, unlocks Item Printer).
  - **Photography Club (`PHOTO`)**: `ReleasePhotoDeco` (`50 BP`), `PhotoDeco1/2` (`100 BP` each), `PhotoMachineLerning` (`150 BP`), `PhotoScan` (`200 BP`, unlocks camera lock-on mark/size/gender readouts).
  - **Art Club (`ART`)**: `ReleaseRoomChange` (`50 BP`), 3 remodel themes (`400 / 400 / 600 BP`), repeatable `RoomChange` (`300 BP`).
  - **Music Club (`MUSIC`)**: `ReleaseBgmChange` (`50 BP`), 4 BGM packs (`100 BP` each; `Bgm4` requires Kitakami clear), `Bgm5` (`250 BP`, requires all clubs).
  - **Terarium Club (`DOME`)**: 4 Biome Biodiversity upgrades `DoomEncount1..4` (`3,000 BP` each = `12,000 BP` total), enabling past-gen starter wild spawns in Savanna, Coastal, Canyon, and Polar Biomes (W5 spawn layer flags).
  - **Director's Request (`BOSS`)**: `BBSchoolHead` (`10 BP`, repeatable — invites Director Cyrano for `shiano` rematch + Shiny Blitzle gift after 3 trades).
- **Special Coaches (30 coaches)**:
  - Invite cost: `200 BP` per visit; up to 2 coaches present simultaneously (triggering any matching row in the 97-row `ClubRoomNpcPairTable`).
  - **Visit 1**: Talk + rematch battle (`su2_bukatu_*`, singles conversion; strip ~~Helping Hand~~ on `su2_bukatu_suguri`, ~~Decorate~~ on `su2_bukatu_taro`) → awards `ClubNpcRewardList` item/outfit/emote/Rotom case.
  - **Visit 2**: Talk + rematch → awards random item from `ClubNpcRandomRewardList` (14 items).
  - **Visit 3**: Talk + Partner-Ribbon Pokémon trade from `ClubNpcTradeList` (30 trades).

## 4. How the League Club Room Plays in Z-A
- **Stock search result** ([README.md](README.md)): Z-A 2.0.2 has 0 `club`/`remodel`/`furniture`/`decor`/`room_custom` packs — no stock room-remodeling UI. It does have `ik.fb.map_replace.MapReplaceDataDBArray` and stock NPC placement/talk/battle systems.
- **Z-A implementation**:
  - **Room**: Uses EB's imported League Club Room (`p1_b2_club`, `EB_dlc_rooms.md`).
  - **PC Board**: Interact trigger at the Club PC opens a hierarchical W25C menu grouped by the 7 `club_type` categories; each purchase debits the W7 BP work counter and sets its persistent unlock flag.
  - **Remodeling (`ART`)**: Swaps Club Room furniture layout via Z-A's stock `MapReplaceDataDBArray` keyed to the active style work value (no custom UI needed).
  - **Music (`MUSIC`)**: Interact trigger at the EB speaker plays unlocked BGM IDs via Wwise audio switch.
  - **Biodiversity (`DOME`)**: Sets the 4 biome-expansion W7 flags read by W5 Terarium wild spawner activation conditions.
  - **Special Coaches**: Active invited coach IDs (2 slots) are stored in W7 work values; entering `p1_b2_club` spawns those 2 W24 SV NPC rigs at the two Club lounge anchors with talk rows for pair banter (`ClubRoomNpcPairTable`), `-tf21` singles rematches, first-time/random rewards (`msg_itemget`), and Visit-3 trades.
  - **Throwing styles (`BASEBALL`)**: Stored as flag/cosmetic unlock; deferred if Z-A's player throw animation graph does not expose alternate ball-throw clips (tracked cleanly without blocking `ClubAll` unlocks).
