# CS — W12 SV alternate forms

Static work for the Claude lead slot. The -02 revision remains the baseline. Private inputs, output and census intermediates live on D:.

## Census

The local Violet 4.0 fixture and Compass 2.1.1.1 produced 62 readable table views. The scan covers all three wild rosters with both stock version masks, fixed encounters, the six slots of every trainer team, gifts, trades, event battles, release data, outbreaks, all 18 regional raid enemy tables, delivery raid enemies and both raid trainer schemas. The two changed Compass raid trainer schemas came from the authenticated local Compass archive. The validated Compass delta supplies the other overrides. `CS/census.json` records the row counts and source tables per key. A selected Scarlet build uses its own local data and its revalidated Compass subset.

These 86 SV species–form keys require W12 -03.

- `25-1` through `25-7`, `25-9`, `27-1`, `28-1`, `37-1`, `38-1`, `50-1`, `51-1`, `58-1`, `59-1`, `74-1`, `75-1`, `76-1`, `88-1`, `89-1`, `100-1`, `101-1`, `103-1`, `110-1`
- `128-1` through `128-3`, `144-1`, `145-1`, `146-1`, `157-1`, `194-1`, `215-1`, `386-1`, `422-1`, `423-1`, `483-1`, `484-1`, `487-1`, `492-1`, `503-1`, `549-1`, `550-1`, `550-2`
- `570-1`, `571-1`, `585-1` through `585-3`, `586-1` through `586-3`, `628-1`, `642-1`, `724-1`, `741-1` through `741-3`, `744-1`, `745-1`, `745-2`, `774-1` through `774-6`, `854-1`
- `869-1`, `869-2`, `869-3`, `869-5`, `869-6`, `888-1`, `889-1`, `892-1`, `893-1`, `898-1`, `898-2`, `901-1`, `902-1`, `916-1`, `917-1`, `934-1`, `946-1`

Three additional references lack a source model. Spinda `327-0` occurs in the fixed table and Gossifleur `829-0` in a stock trainer table. Both lack an SV personal row. Compass references Greninja `658-1` in its fixed and trainer tables. SV has the personal row and only the ordinary Greninja model. The build leaves these three unresolved, with their provenance in the census.

Own Tempo Rockruff `744-1` shares the -02 model and icon, with its own source personal row. Minior `774-1` through `774-6` share the -02 meteor model and need distinct portraits. Female Oinkologne `916-1` keeps the source catalogue's gender field. Female Meowstic and Indeedee already resolve to exact native models. W16 v3 has behavior and animation records for all three check forms. Its wild behavior catalogue has no `0025_09_00` row.

## Lead run order

1. [Census](paldea-w12-cs-census-01-spec.json) freezes the source and exact -02 manifest comparison. The checked Violet census SHA-256 is `9dd742b418b1cdd031d53b3fb8bbfc5442bc1bc7c43bb3774bc446e6bdf8b282`.
2. [Models](paldea-w12-cs-models-01-spec.json) runs W12's Lumiose Toolkit converter against 80 private local SV model folders. Each finished stem is a checkpoint. Repeat if `repeat` is true. The worker log and per-stem reports are under the census-specific D: work directory.
3. [Icons](paldea-w12-cs-icons-01-spec.json) converts 86 local SV portraits with AR's normal and shiny-slot destinations. Repeat if `repeat` is true. Each portrait is a checkpoint.
4. [Tables and probes](paldea-w12-cs-tables-01-spec.json) writes the personal and resource catalogues, form-specific size and movement keys, and Alpha move fallbacks. It uses W12's SV personal conversion for types, abilities, stats, evolutions and Z-A-supported learned moves, and retains the -02 species remap above #1010. Three private probes replace the 130 encounter rows of `a0102`, one exact form per probe, and set the spawner cooldown to 20 seconds.
5. [Seal](paldea-w12-cs-seal-01-spec.json) verifies the -02 inputs, assembles `w12-sv-pokemon-03` and publishes the source-bound `build-03-receipt.json`. Model and portrait output can only add paths. The five replaced tables are written in separate private files. Repeat the same seal command to resume an interrupted assembly.
6. [Wild Zone checks](paldea-w12-cs-wild-zone-01-spec.json) runs Tauros `128-1`, Vulpix `37-1` and Deerling `585-1` once each, with a fresh private save and one -03 alias mount per run. The stock resident must be caught first. After repop, confirm the exact model path read and visible Combat Breed, Alolan and Summer Form appearance. Each run stops at frame 8050 with 14 captures. A successful wrapper exit establishes replay completion. Lead review of the trace and captures establishes the actual spawn.

All six specs pass `BF_spec_lint.py`. Static preflight verified the three controls, the W16 v3 seal, 80 source model folders with the mesh, skeleton, material metadata and idle clip, and all 86 SV portrait headers. The worker imports under W12's Blender Python. A synthetic interrupted assembly resumed and sealed with its baseline file intact. Build conversion, sealed -03 output and native spawning are pending the lead slot.
