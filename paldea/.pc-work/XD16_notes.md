# XD16 notes

## Herba proof chain (queue in this order; one native job at a time)
1. xd-klawf-a03 (queued; XD2_xd-klawf-a03-spec.json, seed lumiose-open-01).
2. After a03 passes: `WF_site_save.py --capture-from xd-klawf-a03 --name xd-klawf-site --hour 10`
   -> seed site-xd-klawf-site.
3. xd-klawf-b05 (XD2_xd-klawf-b05-spec.json, seed site-xd-klawf-site; Klawf phase 1+2 won: [var] writes of the
   phase won flags in f2700-9850).
4. After b05 passes: `WF_site_save.py --capture-from xd-klawf-b05 --name xd-klawf-won` -> seed site-xd-klawf-won.
5. xd-klawf-h02 (XD16_xd-klawf-h02-spec.json, host za-mh-83, seed site-xd-klawf-won), once za-mh-83 is built with
   XD12_tf_grant_anycaller.patch + the Herba grant rows. Pass: `[tf-open] resolved gift 2709` + Sweet Herba
   Mystica in the Bag. h01 (za-mh-82) is superseded by h02. Until steps 2-4 run, h02 lints "missing seed".

## Great Tusk (XD16_edition.py)
Everything for the Scarlet Titan exists in SV's shared data on this PC's Violet image (checked):
- actors nushi_jimen_fp_1082_010/_020 in the same scene files as Treads (SRT 4.0; Treads 8.0)
- model pm1082 (dev 978, DEV_ADONFAN)
- battle rows nusi_978_01/02 (lv 45)
- W9 design titan_great_tusk (Scarlet)
`XD16_edition.py run <builder> [args]` uses the installer-detected edition: it patches the Treads-only tables and
points the fixed 'violet' image at the player's copy, then runs the builder unchanged.
Cannot be produced or proven without a Scarlet copy:
- that a Scarlet RomFS serves these shared files byte-identically (hash check; only Violet is here)
- a Scarlet run/save seed: the Great Tusk size, ground, phase-2 and Herba proofs
- Compass on Scarlet: sv_source raises CompassUnavailable (Compass is a Violet mod), so the Compass-fed pipelines
  (trainers, the finale's Arven team via W6T) need a Scarlet decision
Not done and doable here, but outside XD: XR entrance clips for pm1082 (not requested). XD9/XD12 Treads specs
name spawner spn_un_titan_iro_0001; a Tusk twin needs UN's Scarlet spawner name after a Scarlet-patched UN stage.
