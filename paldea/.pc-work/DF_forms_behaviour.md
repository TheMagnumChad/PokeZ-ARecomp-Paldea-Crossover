# DF · W16 behaviour for W12 alternate forms

The private [overlay-v6 manifest](D:/Games/Paldea/pc-agent-20261114/private/w16/overlay-v6/overlay-manifest.json) is `960941c09f168c04ee27c23aa01967e5f682713ce82c35228239427942446158`. The behaviour table is `9f3c8e45b12c693f0ece560910f4ce4b1bac152daea6f4a335ebc2fe055bc580`. The stage holds 1,391 files. It replaces 91 behaviour records, adds six, and writes 22 animation records. A fresh v5 fixture rebuild matched its pinned manifest and table byte for byte.

DF covers 97 final Z-A slots across the 86 CS forms, six additional W22 bindings and five CU Starmobiles. The learner checks the form's exact SV records, including the applied Compass members, before checking siblings. It then checks for same-species Z-A field behaviour and confines the generic default to non-wild forms. The two fixed forms Palafin Hero `934-1` and Gimmighoul Roaming `946-1` learn from their own species' stock special records. The five Starmobiles inherit Revavroom's single record.

## Coverage

The [private coverage receipt](D:/Games/Paldea/pc-agent-20261114/private/w16/DF-spawn-coverage-01.json) resolves 706 wild or fixed keys, including 51 of the DF forms, with zero generic fallbacks. Fixed-only slots `901-1`, `934-1`, and `946-1` count as spawnable. W5D's three current -02 plans and six world encounter arrays still withhold 28 target forms. The four current W6T manifests admit zero DF forms. The CV stock and Compass catalogues reference 32 DF forms, with zero qualifying for the current arena projection. The wild and fixed coverage includes final-slot projections from the CS source references. W12 -03, -03b and CU need their lead build and subsequent consumer replay to qualify those projections.

The 21 DF slots with generic battle or trainer behaviour are `144-1`, `145-1`, `146-1`, `386-1`, `483-1`, `484-1`, `487-1`, `492-1`, `642-1`, `796-1`, `796-2`, `832-4`, `832-5`, `832-6`, `832-7`, `888-1`, `889-1`, `892-1`, `893-1`, `898-1`, and `898-2`. The receipt also lists inherited non-wild defaults at `832-1` through `832-3`, `998-1` through `998-4`, and `999-1` through `999-4`.

## Lead handoff

Run Python 3.12 with `-B .pc-work/W16_spawn_cover.py --forms stage` to stage on D: or verify the existing v6 and regenerate its private receipt. DF, W16 coverage, and Compass learner self-tests pass. This is static data verification. For a CU composition, give v6 file precedence over CU for the wild catalogue and the five matching `0943_0x_00` records. The v6 catalogue includes all five CU stems and the earlier W16 additions.
