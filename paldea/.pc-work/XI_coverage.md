# XI battle coverage

The private TSV covers 942 species/form keys across 1,918 Paldea source trainer rows (756 Violet, 1,162 Compass), the effective shared trainer table (3,814 rows including 257 IDs absent from stock), and W16's 603-key wild, alpha, custom and form inventory. The source rows include gym, Team Star and League party projections. All named source species resolved to Z-A IDs. Source form numbers are the projected form numbers and can differ from the installed trainer table.

| Static check | Keys flagged |
| --- | ---: |
| Catalogue model and FO model references | 95 |
| Base graph | 255 |
| Motion detector | 255 |
| Battle action and sampled battle idle | 220 |
| Icon | 95 |
| Lock-on effect locator | 530 |
| Lock-on effect locator with the VZ layer | 86 |
| At least one explicit trainer move lacks a stock Z-A AI or battle parameter row | 569 |

85 flagged keys lack a catalogue folder. See the TSV for the affected keys and explicit move names. Trainer move counts combine source and shared explicit moves. Learnable move counts are separate because a source move gap can be handled by native move selection. Three keys have zero supported moves in the checked learnable set. Stock entries are checked against the ROM filesystem and archive index. Source fixtures, presence checks and sampled animation names cannot establish native loading or validate every battle action.

The XI motion fallback maps 62 scoped loose W12 folders with neither motion member to a per-folder base graph and an empty detector. This provides no joint-triggered events, including detector-driven footstep audio. The original 68 figure came from the W12P source pack audit, which used a different input and scope. The fallback stage is a candidate for the lead's native confirmation. The five-opponent spec adds the checked VZ locators for its test forms and edits one trainer row in a separate private overlay. Its fixture round-trips to the intended five opponents and BF spec lint passes.

Private outputs
- D:/Games/Paldea/temp/xi-coverage.tsv
- D:/Games/Paldea/temp/xi-motion-map.tsv
- D:/Games/Paldea/pc-agent-20261114/private/xi-motion-02
- D:/Games/Paldea/temp/xi-specs.txt
