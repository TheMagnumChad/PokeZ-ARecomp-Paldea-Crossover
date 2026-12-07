# Fix 20 trainer propagation

The opt-in `--tf20` mode uses the W6C-20 base and applies Fixes 15–19 to downstream trainer data. The W6T, League, gym test, DLC, and progression generators retain all battle IDs checked against their previous stages. When every party member needs W12P, the trainer receives the stock template’s Binacle at its original lead level. Mixed parties retain their supported members in their original order.

[FR_w12_slots.md](FR_w12_slots.md) records 1,420 original trainer, slot, species, form, and level combinations from the earlier composite stages. It uses the original trainer IDs so source parties can be restored before Fix 17 shortens IDs. The ledger includes both stock and Compass compositions.

## Static verification

| Stage | Verification |
|---|---|
| W6T | All nine W6F rules passed on eight stock and Compass stage variants, including mainland and DLC. Comparing battle-table IDs with each corresponding Fix 7 stage found zero omissions. |
| DK and DW | The stock League releases passed all nine rules. DW reuses its sealed court platform geometry. |
| W25 and DZ | Production field, Normal and Psychic layouts, the QA-open field, and Glaseado passed. |
| W25b | All three held menu layouts and all six held talk layouts passed. Sunflora battle NPCs have battle-group entries. The menu route retains the inherited W6C menu handlers. |
| EC | The DLC layer over its Compass singles base passed all nine rules. |
| PG and ET | The QA-open progression and combined gym stages passed all nine rules with the mounted boss tables included. The combined gym fixture also passed. |
| EK | The effective stock W6T base plus the EK stage-one overlay passed. EK stage one writes four flags and two speech records. Its Nemona battle data comes from the lower layer. The estate encounter still lacks a gameplay binding. |

Private staging used new output directories. Earlier candidates that failed static checks are excluded from the replacement specifications. Static verification does not establish live battle behavior.

## Held replays

`D:/Games/Paldea/temp/held-after-fix19.txt` contains 29 new specifications in the original queue order. They cover 31 distinct control labels, including two two-leg replays. The longest command path is 91 characters. The maximum stop frame is 15,800. Seed-dependent controls refer to the corresponding new predecessor labels.

`python -B .pc-work/BF_spec_lint.py` passed for 20 specifications. Nine remain held for these dependencies.

| Held specs | Missing dependency |
|---|---|
| fr04, fr07, fr13 | W4 Blueberry Plaza manifest for p1_db2b |
| fr05, fr08, fr12 | W4 Mossui manifest for p1_dk1b |
| fr16, fr17, fr26 | New private save and receipt from fr15, fr16, and fr25 respectively |

The missing W4 manifests prevent full mount-path verification for those six DLC specifications. The three save receipts require native completion of their predecessor controls. The held list includes all nine so their order and dependencies are preserved.
