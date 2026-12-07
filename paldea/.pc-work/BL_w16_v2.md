# W16 v2 · Violet overworld behavior

The Violet 4.0.0 build changes 195 of the 1,375 files in the sealed W16 overlay. Both catalogues and the other 1,178 files match byte for byte. A second generation reproduced every file in v2, including its behavior table and diff. The private layer is ready for Claude’s gameplay check. [Private manifest](<D:/Games/Paldea/pc-agent-20261114/private/w16/overlay-v2/overlay-manifest.json>)

| Comparison with sealed W16 | Result |
|---|---:|
| BA behavior donor replacements | 180 |
| Additional behavior records inheriting those replacements | 5 |
| BA locomotion picks validated against their hosts | 19 of 19 |
| Previously held locomotion picks admitted | 3 of 56 |
| Changed movement files | 10 |
| Byte-identical files | 1,180 |

The inherited behavior changes reach W12 slots `793-0`, `793-1` and `825-0` and W18 forms `143-1` and `235-1`. The generator preserves their source and inheritance fields. Each changed behavior row records the reviewed donor and temperament and drops the earlier model confidence and neighbors. Twelve of the 22 movement assignments change from swim to amphibian. W16 encodes both with the same ground and water flags. [Per-key decisions and old/new file hashes](<D:/Games/Paldea/pc-agent-20261114/private/w16/overlay-v2/BL_diff.json>)

## W12 host validation

The prepared W12 `-02` consists of the sealed W12 base plus 15 form additions and updated icons. The build was still pending at review time. BL used the base port/remap receipts and the 15 successful form-specific dry-run rows. It joined each port’s model folder to its species ID through the W12 host catalogue, checked the English host name independently and decoded that species’ stock Z-A movement record. A pick requires the full set of media its W16 pattern enables. [W12 build and dry-run evidence](../CLAUDE-W16-HANDOFF.md)

| Newly admitted | W12 host | Validated media |
|---|---|---|
| Illumise `314-0` | Meloetta | Ground and sky |
| Corphish `341-0` | Wimpod | Ground and water |
| Whimsicott `547-0` | Noibat | Ground and sky |

Of the other 53 held choices, 42 lack at least one required medium on the assigned host. For example, Uxie’s Cubone host and Miraidon’s Xerneas host both expose ground only. The remaining 11 lack an exact-form W12 host receipt. A base-form match alone cannot establish the alternate form’s movement. All 53 retain the sealed assignments. The private diff records every proposal, host, required medium, available medium and decision.

## Private outputs and verification

| Artifact | SHA-256 |
|---|---|
| Sealed W16 manifest | `1b16441ed520c7fc457336c4def454979706360dc678b23413f4217f96078526` |
| W16 v2 manifest | `a23f43aa8e5808bed7879a6bc1826af0e4f6e29e71e5021dfafbe4800d4f6d2f` |
| W16 v2 behavior table | `4a3018b3774a809af312095224bc25d839a84015ab77ac80c9974f8b8427b233` |
| Full private diff | `e3da10fcd86c95287be92d8d160af071ffbd522dd9cf1f32d08bfd3c4ae7d2b1` |

`BL_w16_v2.py` imports the W16 generator, checks its 974-row baseline against the reviewed table and stages into a fresh directory on D:. It compares both sides of every manifest entry with the actual bytes and verifies that the changed paths equal the expected edits. The independent W16 mount verifier checked the file hashes, decoded all 718 generated behavior and 655 movement records, and verified both merged catalogues against stock. The W12 base and W16 v2 manifests have zero overlapping logical paths. [Generator](BL_w16_v2.py)

## Stock Wild Zone 1 check

Claude’s slot spec uses a private copy of the `stock-wild-target-01` save, the existing hidden replay runner and the tested `a0102` approach. Its test-only encounter table puts Psyduck in 44 area rows, Sentret in 43 and Raikou in 43. Alpha chance is zero in those rows. Static readback reproduced all 130 selected rows and the rest of the decoded stock table. The fixture reuses W12’s 20-second repop timer. The runner pins the W12 base and W16 v2 seals. [Slot spec](BL_zone_spec.json) · [Replay plan](BL_zone_plan.json) · [Fixture and mount](BL_zone_qa.py)

1. Confirm the resident encounter clears after the frame-3478 throw. Judge only an identified target that appears after repopulation.
2. On approach, look for Psyduck’s Gentle1 or Sentret’s Gentle2 response before close contact. Both previously had Warlike donors. A close-range retreat is consistent with a Gentle donor. Raikou supplies the existing Cowardice control with a 9 m sensing tag.
3. Record each visible species, approach and first reaction with frame numbers. Record an obscured target, missed repop or unobserved species as inconclusive. A successful load or a file read alone cannot establish the reaction.

`BF_spec_lint.py` returned `OK`. The fixture’s static `--check` passed. The QA label is `bl-v2z1`, with 16 captures, stop frame 8050 and a 600-second slot timeout. Live observations remain pending.
