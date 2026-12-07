# CI · Mesagoza loading stall

The sealed no-plants city omits **180 animation dependencies reachable from its live scene**. The `w4-mesa-np-02` trace contains full reads of all 36 live `.tracn` graphs, followed by no reads of their `.tracs`, `.tracl`, `.tracp`, `.tracr` or `.tracm` dependencies. Each graph has four missing companions and one missing material clip reached through its resource list. The matched tt08 house replay stalled without its clip and reached field control once the clip was staged. That makes incomplete animation loading the leading Mesagoza diagnosis. The retained trace logs storage reads and cannot identify a native readiness flag or a failed archive lookup that never reaches storage. [Town bisect](W4_anim_bisect.py) · [Lead results](../CLAUDE-2-HANDOFF.md#L593)

## Retained run

`w4-mesa-np-02` read its area registry at row 12. Row 1709 read the entire 7,415,068-byte `p1_msc1_0.trscn` at 54.687 seconds on the read clock. This was the final scene and area read. The 8,717 rows from arrival onward contain distinct, full reads, with zero repeated paths or byte ranges. The last `.tracn` was `objects_un_c01oldcity1building02_r2s1.tracn` at row 7927. The last collider followed at row 7929, the last model at 8093 and the last material at 10405. Row 10425 ended the trace at 78.969 seconds with `objects_un_c01squarewall01_04_alb.bntx`. The renderer kept presenting through the f07900 loading tip and returned zero at the scripted stop. There is no Mesagoza field position report. [RomFS trace](D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/w4-mesa-np-02/romfs-reads.log) · [Game log](D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/w4-mesa-np-02/game.log) · [f07900](D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/w4-mesa-np-02/data/build/frames/frame_07900.png)

| Retained route | Scene reads from area entry | Distinct collider reads from area entry | Animation reads and field evidence |
|---|---:|---:|---|
| Mesagoza `w4-mesa-np-02` | 1 | 6,150 | 36 graphs, zero companion or clip reads. Loading tip at f07900, zero field reports. |
| Mesagoza terrain `w4-mesa-terrain-a01` | 1 | 6,078 | Zero graphs. `PLACENAME_p1_msb1` and audio continue after scene assets. |
| tt08 `w4-tb08-hs1-a01` → `w4-ab08-hs1c-a01` | 1 each | — | The same house graph reads in both. The fixed run reads all four companions and its `.tracm`, then reports `PLACENAME_p1_bk08`. The full fixed town also reaches field. |
| Kitakami `w4d-k1-mossui-a01` | 39 | 8,672 | 12 graphs, 48 companions and 12 clips. `PLACENAME_p1_dlc1` and continuing audio. Last scene `p1_g1200_0.trscn`, row 1746. |
| Terarium `w4d-b2-plaza-a01` | 41 | 11,290 | Zero graphs in the read window. `PLACENAME_p1_dlc2` and continuing audio. Last scene `p1_g2200_0.trscn`, row 1746. |
| Paldea `w4-ws-long-a02` | 201 | 8,052 | Zero graphs in the read window. Three `PLACENAME_p1_wrld` position reports. Last scene `p1_g0200_0.trscn`, row 1908. |

The mounted Mesagoza scene contains 6,250 scene roots, 12,745 total graph nodes, 44 AnimationComponents and 6,245 CollisionComponents. That is 11,755 collision components below the 18,000 W4 window. `p1_reg1` already reached field control with a 23.8 MB resident scene and 17,965 colliders. The 72 distinct live Mesagoza place collider files are legacy `20210100` `hknpCompressedMeshShape` payloads. All were read in full, which establishes delivery. A separate native shape incompatibility remains possible. Preserve them in this replay so the animation change is isolated. [Resident-region result](../CLAUDE-2-HANDOFF.md#L347) · [Prior shape investigation](AL_town_stall.md)

All direct scene targets exist. The resource audit found 152 missing companion references across the 38 staged graphs, including the two graphs outside the live root graph. Resolving the lists exposes the additional missing clips. All 164 accessed `.trmtr` files were read in full, and all nine shader labels in them also appear on materials read by the successful Mossui import. The game log has the same startup `not found 4404` cache message and zero failures as the controls. There is no per-material shader error or named navigation read in the arrival window. The city scene and terrain control both have an empty inherited Hotel subscene vector. Mesagoza uses one resident scene, while the successful W4D and `p1_wrld` imports carry their own linked block or detail scenes. The trace and the registry comparison supply no evidence of an unresolved streaming group. [Streaming topology](W4D_dlc_world.md) · [Paldea scene audit](BZ_transitions.md#sealed-p1_wrld-audit)

## Versioned stage and acceptance

The Mesagoza generator forks the signed `p1_msc1` overlay into fresh `p1_mc02`. It walks the length-prefixed animation references and resolves the exact assets against the local Violet fixture. All original 9,227 non-scene assets are linked with matching sizes, hashes and NTFS file identities. The two scene copies change only the seven-character area label, and reversing the registry identity change restores the original registry byte for byte. The six tiles, 76 city roots, model and collision assets, streaming policy and supported start are preserved. The old manifest still hashes to `4280a33c1cf9917e6fee1d6f0ac513765546c4a3e14f3b01fefbaa87f22847f8`. [Generator](CI_mesagoza_stage.py) · [Stage manifest](D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging/p1_mc02/overlay/overlay-manifest.json)

The new stage adds 191 files totaling 129,656 bytes. Each of the four companion types has 38 files. There are 37 `.tracm` clips and two `.tranm` clips. Readback follows all 38 graphs to zero missing paths. The independent W4 check reports all 39 named clips present. Two synthetic fixtures passed for relative clip resolution, duplicate or untyped strings and missing-resource refusal. Python 3.12 also verified the two travel tables retarget to the new area, the original replay inputs match and the runner enables the long-path-safe read-only W4 asset mount. BF lint returned `OK` with no path warning. [Runner](CI_run_mesagoza.py) · [Hard-link precedent](BU_w6c_growth.md)

Lead replay `paldea-unified-za-w4-mesa-anim-01` uses QA label `ci-mesa-a01`, the original supported arrival, the same private seed and internal inputs, eight captures, stop f08020 and a 600-second timeout. Confirm reads of the numbered city scene and its new animation dependencies, then look for the city HUD, camera response and walking through f07900. If the load stalls after the new dependencies arrive, the strongest remaining discriminator is a separate same-component collider substitution replay. CE’s existing city-door replay still uses `p1_msc1`. Update that fixture only after this standalone city run verifies field control. [Rerun spec](CI_w4-mesa-anim-01-spec.json) · [Control](CI_w4-mesa-anim-01.json) · [CE handoff](CE_transitions.md)

## Evidence hashes

| Artifact | SHA-256 |
|---|---|
| Mesagoza stalled RomFS trace | `00009a8c09b4e79fd5d717627b955e28c9dbf00a7dcc4f5d9ae4abe5d282a847` |
| Mesagoza stalled game log | `bbacdf9bf09b60368b23224cb36dca5b9c08ef80855517c61385507a530d9e07` |
| Mesagoza stalled f07900 | `e9d6a48a03880a1374ab082a68394281c7caca70ac003acf8c91cbf2b110990b` |
| Mesagoza terrain trace | `a788f82cad064cb3dd74b849be3bb551638baee01819db90dac8186b6b7d8231` |
| tt08 one house stalled trace | `ab79bb60914bfc94d3607a7c55ff7e3ef636ee251732fd53d9f7dec2a2291f26` |
| tt08 one house fixed trace | `80b1c6ad886f3f97143a577b69006e56542586bdbaa62979099e2ecb1d868` |
| tt08 full town fixed trace | `b9091e45edb50fa676c61422a375468e8436e2d293dd5c755aba36d1ae9c9638` |
| Mossui trace | `dfa0894cc350f977b25b6220f69ac65b122c1b9c3ff889fdec7219573072040e` |
| Terarium trace | `fb3c5e47c61156312816b371565e258bf3996ac7b823691be23eb57a98d87dfe` |
| `p1_wrld` trace | `a7c3e4ac2b064705ea2757c822a37f97b3964e932beeb35edecfe4164e58107` |
| `p1_mc02` manifest | `1e982cafe1a7597938c508c9136b2d465757eb08d127b988759ab5c1ad1bd20b` |
