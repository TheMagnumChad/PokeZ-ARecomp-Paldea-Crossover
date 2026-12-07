# Stretch R — Regional Pokédex order and combined UI

The private data under `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/R/dex_order_01.json` contains the five stock ordered lists and their exact native species and admitted number-bearing forms. Violet's 1,424 unique personal keys store native DevID/form in slot 0 and the Paldea, Kitakami and Blueberry numbers in unsigned 16-bit slots `2`, `3` and `4`.

| Violet region | Display numbers | Ordering controls |
| --- | --- | --- |
| Paldea | 1–400 | The three starter families occupy 1–9. |
| Kitakami | 1–200 | The Spinarak and Yanma families occupy 1–4. |
| Blueberry Academy | 1–243 | Doduo, Dodrio and Exeggcute occupy 1–3. |

All three sets are contiguous with one native species per number. Forms share their region's number. Some entries are numbered only on a nonzero form, so a form-zero filter would drop valid entries. Violet's separate distribution, blacklist and memo data/reflection pairs join the stock UI pack. They supply different data from the regional number fields.

Z-A's cached `pokedex_contents_data.bin` stores 232 Lumiose and 132 Hyperspace members. Each row contains file position, native species and dex group. Display order comes from slot `2` of the exact stock personal record after joining only those membership rows. Lumiose has positions 1–232 and Hyperspace 233–364. The stock list and message assets and the `(devNo, formNo)` blacklist have separate owners. The local toolkit also warns that list sizes may be fixed in native code.

Keep stock Lumiose and Hyperspace membership and state intact. The combined UI needs discrete region views with independent order, progress totals, habitats, names/descriptions and encounter registration. Add Kitakami and Blueberry views under their real unlock gates. Use a canonical species/form bridge for caught and seen state, then derive each regional view from that state while preserving form variants and original regional numbering. A regional view and a native serialization ordinal are different fields. Validate sizes, in-region walking and independent Save/Continue before sharing caught-state writes across campaigns.

The exact stock Z-A personal cache also resolves Task G's previously unknown numeric membership: 806 of its 824 requested pairs exist in that table, and the other 18 are listed privately. Numeric presence leaves model/behavior availability and cross-release form semantics to their separate checks.
