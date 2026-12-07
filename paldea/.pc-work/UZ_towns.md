# UZ town load smokes

Run these hidden replays in the order listed in `D:/Games/Paldea/temp/uz-new-specs.txt`. The list follows early story and the suggested gym circuit, with nearby side towns inserted. Spawns use the SP fly-03 native coordinates, including the landing lift. The fixed pad routes are candidates for native calibration.

| Spec | Town and root | SP row and spawn (x, y, z) | Look for |
| --- | --- | --- | --- |
| `uz-lp` | Los Platos, `p1_wrlv` / `nt02[sm]` | `PC_02` (2467.736, 60.300, -1121.100) | Pond, low houses and Center kiosk |
| `uz-mx` | Mesagoza exterior, `p1_wrlv` / `nc01[rsm]` | `C01_westgate` (2060.895, 119.745, -1659.684) | Outer city walls and west gate approach |
| `uz-ms` | Mesagoza south, `p1_msc1` / `msc1` | `PC_03` (2417.820, 99.890, -1380.000) | South avenue, central mosaic and Academy stairs |
| `uz-mw` | Mesagoza west, `p1_msc1` / `msc1` | `PC_04` (2329.630, 128.850, -1714.727) | West storefronts and paved approach to the plaza |
| `uz-me` | Mesagoza east, `p1_msc1` / `msc1` | `PC_05` (2624.790, 119.920, -1679.460) | East storefronts and paved approach to the plaza |
| `uz-ct` | Cortondo, `p1_wrlv` / `nt03[sm]` | `PC_07` (1524.280, 106.750, -1658.609) | Olive planters, low terracotta houses and the town square |
| `uz-ar` | Artazon, `p1_wrlv` / `nt04[smx]` | `PC_19` (3614.490, 151.190, -1760.156) | Sculptures, windmill and planted plaza |
| `uz-lv` | Levincia, `p1_wrlv` / `nc03[sml]` | `PC_22` (4041.856, 43.580, -2444.465) | Modern towers, harbor and the arena bridge approach |
| `uz-ca` | Cascarrafa, `p1_wrlv` / `nc02[sm]` | `PC_12` (1396.683, 174.910, -2786.418) | Blue and white buildings, water channels and lift approach |
| `uz-pm` | Porto Marinada, `p1_wrlv` / `nt05[sm]` | `PC_14` (627.210, 85.430, -3149.080) | Market canopy and harbor-facing lane |
| `uz-md` | Medali, `p1_wrlv` / `nt06[sm]` | `PC_15` (1903.994, 153.800, -3173.060) | Paved restaurant row and Treasure Eatery frontage |
| `uz-zp` | Zapapico, `p1_wrlv` / `nt07[sm]` | `PC_26` (3039.911, 160.850, -2855.766) | Stone terraces, mining-town houses and open square |
| `uz-af` | Alfornada, `p1_wrlv` / `nt09[sm]` | `PC_10` (772.791, 301.080, -1096.450) | Mosaic paving and the observatory roofline |
| `uz-mn` | Montenevera, `p1_wrlv` / `nt08[sm]` | `PC_28` (2721.289, 477.329, -4098.901) | Snow-covered chalet roofs and stage or gym approach |
| `uz-gl` | Glaseado Gym, `p1_wrlv` / `g0507` | `PC_33` (2892.584, 605.750, -3786.306) | Snowfield, Center and ski-gym approach |
| `uz-mo` | Mossui Town, `p1_dlc1` / `pk10` | `S1_PC_01` (1155.704, 110.873, -505.890) | Community Center frontage and village road |
| `uz-bb` | Terarium Central Plaza, `p1_dlc2` / `pbcy` | `S2_PC_01` (991.150, 158.750, -975.658) | Plaza paving, fountain and biome access paths |

The Mesagoza fly points share the released DY city root `p1_msc1`. The exterior is a streamed `p1_wrlv` part. Glaseado uses the ski-gym field approach. The retained DLC roots `p1_dlc1` and `p1_dlc2` are the available W21 base stages. The later `p1_dk1v` and `p1_db2v` compositions are absent locally.

The runner requires a position report for the destination and a positive RomFS read of the target scene. It checks eight frames across 5,400 game frames and leaves profiling disabled. Visual landmark and movement checks require native runs.

All 17 specs passed deep lint and the staged scene and label checks. The Cortondo and Mesagoza south dry checks passed against the retained MH17 host. The earlier Cortondo receipt and logs also passed the new load assertions.
