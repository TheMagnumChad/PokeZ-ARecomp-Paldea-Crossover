# DP NPC interaction tables

Claimed DP. Reviewed the Fix 4 and DL handoffs. The eleven held controls require new stages and labels. Native replays are gated on yng1-a07 showing a battle.

W6C now accepts verified base tables for both Fix 4 writers. W6T extends the sealed -06 tables for Paldea and each DLC region, and selects the original stage suffix when loading a held control.

CH now builds service interactions against the selected Z-A map and speech tables. Its stage fixture checks every nurse and clerk, the original map row order and the speech-table contents. The replay keeps the prior one-unit approach.

CV uses the shared Fix 4 tables for raid attendants in rotations and Poco controls. Boss victory triggers retain their separate result table and reward order. Previous replay labels still resolve to their sealed stages.

DK now layers League interactions on the form-aware W6T map and speech tables, including alternate Compass teams and Nemona starter selections. The fixture checks League speech rows against that exact base.

All three CH stages passed readback and functional fixtures. Stock DK staged 14 actors and 16 teams. The fresh Katy control pins its new manifest, approaches within one unit and retains repeat talk and save within 16,200 frames.

Read all 2,578 stock speech IDs directly from the first string field. The shared writer now detects collisions regardless of the shape of the other fields and fully decodes only the Driver donor. Both Poco sealed-control checks and the stock League gates/rewards fixture passed.

Both CV rotations match their held encounter selections, with 62 stock and 65 Compass attendants. The two Poco controls each have one attendant. Decoded their triggers and speech rows, and compared the dispatch conditions and commands with tf1. Readback also passed on the three CH stages and the stock League. The old CH fixture and old stock W6T control still pass.

The fresh Katy label makes some private mount targets 264 characters long. The DK loader now uses extended Windows paths for that layer. The two CV control mounts stay within 251 characters.

All five stock W6T profiles reproduced their staged files and manifests, including both combined-DLC modes and the form-aware League base. The W6C spawner fixture joined all 255 actors in stock Paldea. The static DK loader fixture verified 14 selected talk triggers on a disposable stock base. Five duplicate-ID checks passed across the shared map and speech writers.

Both League fixtures passed for 14 actors each, 16 stock teams and 48 Compass teams. The complete stock League manifest and all 60 files reproduced in memory. Existing CH and stock League tf1 fixtures and the progression writer suite also passed.

The Compass League also reproduced all 60 files and its manifest. Disposable stock and Compass loader fixtures exercised alternate team selection, including option 2 and the water-starter rival on Compass. All 14 dispatches per fixture selected their expected battle IDs and preserved their speech rows. Both temporary fixture copies were removed.

## Held replay specs

Run only after **w6c-yng1-a07 shows a battle**. Both Compass Paldea controls also depend on the stock trio. CV retains its CR arena and NPC proof prerequisites. CM requires the corresponding sealed W4D world and passing regional replay. DK retains its qualified W12 -03b and W16 v6 stack. The two Plaza controls check scenery in the skip-doubles profile.

- [CH_ch-los-platos-02-tf4-spec.json](CH_ch-los-platos-02-tf4-spec.json)
- [CM_cm-b2b-plaza-c01-t1-tf4-spec.json](CM_cm-b2b-plaza-c01-t1-tf4-spec.json)
- [CM_cm-b2b-plaza-s01-t1-tf4-spec.json](CM_cm-b2b-plaza-s01-t1-tf4-spec.json)
- [CM_cm-k1b-mossui-c01-t1-tf4-spec.json](CM_cm-k1b-mossui-c01-t1-tf4-spec.json)
- [CM_cm-k1b-mossui-s01-t1-tf4-spec.json](CM_cm-k1b-mossui-s01-t1-tf4-spec.json)
- [CV_cv-poco-raid-1s-03-tf4-spec.json](CV_cv-poco-raid-1s-03-tf4-spec.json)
- [CV_cv-poco-raid-5s-03-tf4-spec.json](CV_cv-poco-raid-5s-03-tf4-spec.json)
- [W6D_w6t-compass-double-ds01-t1-tf4-spec.json](W6D_w6t-compass-double-ds01-t1-tf4-spec.json)
- [W6T_w6t-compass-trio-a01-t1-tf4-spec.json](W6T_w6t-compass-trio-a01-t1-tf4-spec.json)
- [W6T_w6t-trio-a02-t1-tf4-spec.json](W6T_w6t-trio-a02-t1-tf4-spec.json)
- [DK_katy_cortondo_01-tf4-spec.json](DK_katy_cortondo_01-tf4-spec.json)

All eleven passed BF lint with the pinned Windows Codex Python. The maximum stop is 16,200 frames, capture count is 18 and timeout is 2,400 seconds. All scripted actions finish within their control bounds. Each of the ten tf1 replacements preserves its held inputs, positions and captures. The three Paldea trainer routes and the Katy base resolved both map roots. The four CM routes resolved both travel tables and still await their regional W4D map roots.

## Final static verification

All ten W6T rebuild comparisons matched every staged file and manifest. Checked 19 new stage inventories against their sealed tf1 counterparts. Each replaces the global trigger override with the map trigger and speech tables. All 10,180 other file records match. For each stage, the stock map rows retain their original order, every authored NPC has exactly one matching map trigger with its prior conditions and commands, and exactly one Driver-shaped speech row. All generated game components are private on D:. No compiler, native job, lock operation or commit was performed.
