# XK battle-form coverage

Use the overlay with the private `w12-sv-pokemon-03-pw` revision. The replacement resource table and personal table inherit that revision. Apply the remap table when writing the Paldea trainer/wild source tables.

- `private/w12-xk-forms-01/evidence.tsv` enumerates the 40 requested keys. The stock Z-A and five local W12 resource tables examined had no exact entries for these keys. No requested SV model path exists in the stock archive index.
- W12's base candidate pass excludes alternate-form rows. The PW follow-up has an explicit form list and these keys fall outside it. The SV resource paths provide the real folder identifiers; examples include regional suffixes like `_00_11` and `_00_41`, and the species-to-resource numbering differences for Decidueye, Minior, Alcremie, Urshifu, Basculegion, Spidops and Bramblin. The battle species keys stay in Z-A's existing species slots.
- For Minior, use the six SV catalogue entries that point to the existing W12 shell mesh. They carry distinct variant and skeleton selectors. Alcremie's SV cream entries use different material tables and mesh descriptors. Keep them and share byte-identical geometry buffers. Distinct vertex buffers are retained.
- Greninja 658/1 has no model entry in either source catalogue. Route it to 658/0. Gossifleur 829/0 has no model entry in either catalogue and cannot map to a form 0 asset. Its two audited Paldea trainer source references require a lead decision on a species replacement or an additional owned donor. Leave the key unresolved so the static check fails visibly.
- W12 PW already provides personal records for the spec's five forms. The separate XK personal step fills Bloodmoon Ursaluna 901/1 using W12's conversion logic.

The native spec needs the XK overlay and a locator manifest at `private/w12-xk-locators-01/w12-xk-locators-01.json`. The VZ request list maps each missing locator path to the battle keys that use it. The fixture round-trip confirms the send-out order in the trainer table. The lead still needs to run and review the capture sequence.

