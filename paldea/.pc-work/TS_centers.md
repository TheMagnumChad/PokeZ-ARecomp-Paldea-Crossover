# Paldea Pokémon Center services

The local Violet 4.0.0 scene and map records identify 34 simultaneous Paldea Centers, including 31 in the field and three in Mesagoza. Each Center has one `pokecen_woman`, one `shop_man`, and one `pokecen_wazamachine_machine`, with two talk positions per service. The English map labels below come from the matching Pokémon Center map pins. H means party healing, M means the friendly Mart, and T means the TM Machine. Boxes are available from the menu and require no counter service. Kitakami and the Terarium have separate service layouts.

The port column describes the W21 inputs before TS. The numbers are suffixes of the `npc_ch_service_NNNN` placement IDs in the retained stock Violet CH audit. W21 builds the same role-based rows from the selected edition and profile, so IDs can shift. Actor placement and talk tables include the release `p1_wrlv` field and Mesagoza. The audit describes routes declared in data.

| Center | SV services | Port services | Gap |
| --- | --- | --- | --- |
| Los Platos (East) (PC_02) | H, M, T | Nurse 0037, Mart 0036, QY menu and clerk contact | Nurse contact opens a combined menu. TM |
| Mesagoza (South) (PC_03) | H, M, T | Nurse 0026, Mart 0024, QY field-side menu and clerk contact | City contacts and TM |
| Mesagoza (West) (PC_04) | H, M, T | Nurse 0034, Mart 0032, QY menu and clerk contact | Nurse contact opens a combined menu. TM |
| Mesagoza (East) (PC_05) | H, M, T | Nurse 0030, Mart 0028, QY menu and clerk contact | Nurse contact opens a combined menu. TM |
| South Province (Area Two) (PC_06) | H, M, T | Nurse 0041, Mart 0040 | Contacts and TM |
| Cortondo (East) (PC_07) | H, M, T | Nurse 0043, Mart 0042 | Contacts and TM |
| Cortondo (West) (PC_08) | H, M, T | Nurse 0045, Mart 0044 | Contacts and TM |
| West Province (Area One) - Central (PC_09) | H, M, T | Nurse 0057, Mart 0056 | Contacts and TM |
| Alfornada (PC_10) | H, M, T | Nurse 0047, Mart 0046 | Contacts and TM |
| West Province (Area One) - North (PC_11) | H, M, T | Nurse 0059, Mart 0058 | Contacts and TM |
| Cascarrafa (West) (PC_12) | H, M, T | Nurse 0061, Mart 0060 | Contacts and TM |
| Cascarrafa (North) (PC_13) | H, M, T | Nurse 0063, Mart 0062 | Contacts and TM |
| Porto Marinada (PC_14) | H, M, T | Nurse 0065, Mart 0064 | Contacts and TM |
| Medali (West) (PC_15) | H, M, T | Nurse 0067, Mart 0066 | Contacts and TM |
| South Province (Area Three) (PC_16) | H, M, T | Nurse 0051, Mart 0050 | Contacts and TM |
| South Province (Area Five) (PC_17) | H, M, T | Nurse 0049, Mart 0048 | Contacts and TM |
| Artazon (East) (PC_18) | H, M, T | Nurse 0053, Mart 0052 | Contacts and TM |
| Artazon (West) (PC_19) | H, M, T | Nurse 0055, Mart 0054 | Contacts and TM |
| East Province (Area One) (PC_20) | H, M, T | Nurse 0077, Mart 0076 | Contacts and TM |
| East Province (Area Two) (PC_21) | H, M, T | Nurse 0079, Mart 0078 | Contacts and TM |
| Levincia (South) (PC_22) | H, M, T | Nurse 0081, Mart 0080 | Contacts and TM |
| Levincia (North) (PC_23) | H, M, T | Nurse 0071, Mart 0070 | Contacts and TM |
| East Province (Area Three) (PC_24) | H, M, T | Nurse 0073, Mart 0072 | Contacts and TM |
| Zapapico (East) (PC_25) | H, M, T | Nurse 0075, Mart 0074 | Contacts and TM |
| Zapapico (West) (PC_26) | H, M, T | Nurse 0083, Mart 0082 | Contacts and TM |
| Dalizapa Passage (PC_27) | H, M, T | Nurse 0087, Mart 0086 | Contacts and TM |
| Montenevera (PC_28) | H, M, T | Nurse 0089, Mart 0088 | Contacts and TM |
| North Province (Area One) (PC_29) | H, M, T | Nurse 0095, Mart 0094 | Contacts and TM |
| North Province (Area Two) (PC_30) | H, M, T | Nurse 0097, Mart 0096 | Contacts and TM |
| Pokémon League (PC_31) | H, M, T | Nurse 0039, Mart 0038 | Contacts and TM |
| Glaseado Mountain (PC_32) | H, M, T | Nurse 0091, Mart 0090 | Contacts and TM |
| Glaseado Gym (PC_33) | H, M, T | Nurse 0085, Mart 0084 | Contacts and TM |
| Medali (East) (PC_34) | H, M, T | Nurse 0069, Mart 0068 | Contacts and TM |
| North Province (Area Three) (PC_35) | H, M, T | Nurse 0093, Mart 0092 | Contacts and TM |

## Dispatch and stock

- Each nurse row invokes `PokemonCenterEvent(CH_CENTER_HEAL)`. CH calls Z-A's `SBB474E73F41926D0` recovery routine used by the Lumiose service and then shows the stock recovery message. Each clerk row invokes `PokemonCenterEvent(CH_CENTER_MART)`. CH counts the eight gym badge flags and calls the stock buy operation `S3ABCFEF1B4CD2D99` with `ch_mart_0` through `ch_mart_8`.
- Violet's friendly-shop table maps `shop00` to one shared lineup. W21 CH applies the selected stock or Compass source, W19 item mappings, minimum badge counts and per-item flag predicates to that lineup. The retained fixtures expose 24 stock and 42 Compass SKUs across the tiers. Poké Doll is withheld because the port has no matching item and flee behavior. TS checks all nine lineups, including item gates and sort order, against the selected CH stage before and after composing the HC/RR shop data.
- QY mounts Mesagoza South on the field side of the city gate. The Violet census places its NPCs and talk anchors in Mesagoza. The four QY contacts match the Mesagoza South positions exactly. TS keeps those four field-side contacts and adds the direct contacts in Mesagoza.
- Enable with `W21_TS_CENTERS=1` when installing and composing W21. The option adds one graph step and a `t` suffix to the release output directory for a separate seal. TS replaces the counter contacts with role-specific direct dispatch, using the two SV approach positions for each role. It keeps the CH NPC and Mart data and the 40 QY storefront contacts. In each retained profile the contact count rises from 56 to 180, with 140 Center contacts including the four field-side contacts. The trigger count rises from 67 to 189 because 124 net contacts are added and the two combined-menu result routes are removed. No additional actor or shop inventory rows are needed.

## TM Machine recommendation

Keep common TMs as one-time permanent unlocks in the existing IJ/QU town shops. QU supplies town progression and owned-item gating in that system. Use the counter machine as a directory for those shops and for the existing reward or field-pickup routes. A later interactive version could show eligibility and ownership from the same data while leaving the acquisition source and once-per-TM behavior intact. The Center Mart uses the ordinary friendly-shop lineup.

## Verification

Static composition passed for both retained profiles using the CE/DY leaves and CH event and stock tables. The scripted event fixture reached recovery and the nine expected Mart routes. Both Mesagoza East specs passed deep lint. They use private save copies and require authenticated save readback. Healing must restore the damaged lead to maximum HP. Buying must add exactly one Mart unit and debit money. Script timing, visuals, live native behavior and a complete W21 install remain unverified.
