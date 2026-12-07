# GQ world-stage pin review

Six GH entries would exit at startup. GH_mesagoza checks the shared world before dispatching any command, including city and room staging and controls that mount other areas. Its exact W4P2 mode requires pinned cliff LOD, minimum fade and disabled clod shadows. Neither fk-all-st nor the intervening LEAD_w4all-st01 requests these options. Both compose terrain revision w4t-2 (explicit keep or the keep default).

The GQ gate, ci, city-st, stairs, room-st and return specs read the current terrain revision at startup. Each retains the original mount and evidence checks. The stairs gate uses the fresh GQ gate and CI receipt labels and resolves the city identifier from CE_transitions. All six passed BF_spec_lint.py --deep. This was a static review.

| Consumers | Shared-world check |
|---|---|
| EK5, GB uva/naranja, GK 998/999 | No shared-world mount. EK5 mounts W12/W16 and its own overlay, GB mounts uniforms, and GK links its GE/GK encounter inputs. |
| W9X Klawf | Requires w4t-2. The control digest seals W9X's own overlay. World roots are checked against the manifest read at runtime. fk-all-st supplies the required revision. |
| W4P2 terrain, gym stage and gym | Intentionally require the W4P2 composition or its door stage. They precede fk-all-st. |
| FO Cortondo, FT terrain, W4T terrain, CC horizon, EN cave and grass, W4Town Cortondo and Levincia, FP terrain | Plans select the area and position. Standard W4 mount validates files against the current manifest. FT ER off/on use the separate W4T2 fixture runner. |
| FU a through e | A uses the shared stage plus FP town scene checks. B through D compose temporary worlds. E uses the shared base mount. All 52 old scene hashes in the FP index agree with the current world manifest. The index checks individual scene inputs. |
| DT Cortondo and Levincia, DX Artazon | Require the town layer and compatible tables/assets or placement inputs. The DT/DX release receipts identify supplementary layers. Neither pins the entire shared composition. |

The replacement map uses repository-relative spec paths in queue order. A successful future composition and live mount remain unverified.
