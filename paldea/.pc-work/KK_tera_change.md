# KK · Tera Type change service

**Superseded by KP (2026-12-01): see [KP_tera.md](KP_tera.md).** The user wants SV 1:1: the service is the chef in **Medali's Treasure Eatery** (`a_t06_g10`, port room `p1_dmed`), not a Mesagoza League counter (the relocation proposed below is withdrawn). KP closed the open trace from Violet's `main_dynamic.blua` prototype `/6073` (`EV_SUB_SUB_011`, actor `tr0430_chef`, text bank `script/sub_011`):

- Cost **50** of the matching shard (one class constant). Menu lists only types with ≥ 50 in the bag, plus "How does this work?" and "Not now". First visit: **+50 Normal Shards** (item 1862) and straight to the Pokémon pick.
- Checks in order: Egg, locked-type form, already that type; then a yes/no; then fade + sound, −50, set the Tera type, two closing lines, and `FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR` set (only by a finished change, so the gift repeats until then).
- **Stellar has no unlock flag in the script**: it is the 19th table row (gem 99, item 2549) and shows when the bag holds ≥ 50 Stellar Shards. The "Indigo Disk completion" gate proposed earlier is not SV behaviour.
- Item rows are W19/BI staged rows (Z-A 2690–2708), not KB's raid rows. Persistence is W9T's `W9T-TERA 1` companion (`KP_chef.commit_change`).

Data, reference model (`KP_chef.py self-test`), A-button point (HM `pos_object`), SV text bank and the QA spec `KP_kp-tera-a01-spec.json` (lint --deep OK, unrun) are listed in KP_tera.md. The host part is plan-only, label **mh-30** on mh-29 (`kp-tera`).

## Original KK notes still valid

- BK_mega_tera.md proposes the 50-shard service; searches of authored notes and stages found no implemented chef transaction. Buying shards in CH and changing a Pokémon's type are separate interactions.
- W9T persistence: match by EC, trainer ID and PID; species/form are descriptive; keep `orig`, write `over` (0–17, 99 Stellar); reject ambiguous identities; unenrolled ordinary Pokémon enroll their first natural type (BK rule). PA9 offsets 0x94–0x9F are Plus Move flags, so the type lives only in the companion. `W9T_tera6.c` activation currently selects a special-form lock or `qa_type`; the production path must read the matched override, falling back to `orig`, and refresh the loaded record after confirmation.
- Transaction safety: bind a pending transaction to the save generation and both prior values; publish the new companion generation only against its matching saved main digest; on reload finish a matching committed pair or discard the pending change for an unchanged save; an ambiguous pair suspends recovery with no further debit. An atomic companion rename alone cannot commit the native bag.
- Acceptance for the lead's slot: compare 49 and 50 matching shards, mixed stacks, cancel at each prompt, repeat confirmation, first gift across reload, Stellar with 49/50, eggs and locked forms; verify exactly one debit, then reorder the party, evolve and reload; confirm only the changed Pokémon uses the chosen battle type and crown; interrupt between save and companion publication and verify recovery. No native validation performed.
