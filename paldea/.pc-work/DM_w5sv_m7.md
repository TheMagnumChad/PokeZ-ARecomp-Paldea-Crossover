# DM · W5SV v4 merged-host reruns

Claimed the static investigation of the mh-07 observe, stock and Compass runs. Claude holds the native test window.

All three outer profiles closed with exit 1 and no early-stop reason. Each inner game receipt reports exit 0 and a complete render series (5/5 observe, 18/18 on each placement run). The summary read an empty wanted-capture list because the merged runner registered its label in v4 alone, while the completion helper looks it up in v1. All three install lines matched, including both file-backed tables.

Observe recorded 180 passes in its last totals, six stock commits and six joined records. Its only missing required event was `life`. At frames 1270 and 1800 the player and companion face the green Wild Zone 1 gate. By 2290 they have approached it, and at 2600 and 2890 it is still closed. Observe mode never requests placement.

Stock and Compass each recorded 17 commits (14 observer, three other), zero wild commits, zero passes and zero placements. Their W5R reports show the p1_0501 container and tables were read, but no lottery draw, numbered leaf, spawner setup or slot 53. In both, frame 3040 is black, 4220 and 5300 show the player and a small companion on pale terrain, 6700 is black and 7790 shows the player facing a green slope. The changing views and completed receipts give no indication of a frozen renderer. The companion provides no evidence of a wild placement.

The mh-07 wrapper required exactly one switch even for placement. W5R's native registration path requires `LARECOMP_W5R_ZONE_LOTTERY=1` in addition to W5SV. W5R zone-05 demonstrated native create and re-entry on reg-03, whose moved stock control is outside the old table's one-metre carrier match. The reruns will pair that same carrier layer with regenerated v4 tables. The observe route will use the stock gate interaction and catch sequence from w12-spawn-zone-01. The newest built host with v4 is mh-08. Its build and both all-off smokes passed. mh-09 has a source manifest only.

## Runner and stage

The merged runner now registers the actual plan with both summary lookups. It checks the exact expected switch set for each run. The placement checks require the W5R install, successful draw and refresh for p1_0501, and the W5SV install with the receipt's point count, carrier count, generation values and tag. Stock and Compass share a tag because it identifies their common points. The install's generation values distinguish their rules. The existing placement, native-create and wild-record gates still apply.

The private stage `D:/Games/Paldea/pc-agent-20261114/private/w5/dm-reg03-01` was generated with [DM_reg03_tables.py](DM_reg03_tables.py). Both tables bind to the sealed reg-03 manifest and decode successfully. All 110 points, 11 pools and their phase masks match the previous point set. There are 17 carrier centers. Stock uses a 25–40 m ring, 45 m despawn and cap 15. Compass uses 20–60 m, 80 m despawn and effective cap 18. No host rebuild is required.

## Validation and lead run order

Replaying the parsers in memory against all three archived game logs recovered their original stop frames and capture schedules. Observe still fails only `life_seen`. Both placement runs still fail `passes_seen`, `need_seen`, `placed`, `native_create_seen`, `native_create_at_violet_point` and `record_at_violet_point`. Historical receipts were preserved. Synthetic install fixtures passed for both new profiles and rejected a wrong switch count, a failed lottery install and the other table's generation values.

The mh-08 host pin reproduced the closed receipt. All three fresh specs passed BF_spec_lint without warnings and use Codex Python 3.12 on C:, with a 900-second outer timeout. Run in this order through the lead's existing slot.

| Spec | Stop | Captures | Evidence needed |
|---|---:|---:|---|
| [Observe](DM_m8-obs-spec.json) | 8050 | 14 | Open Wild Zone 1, target and throw. Require the wild-job life line. The function profile covers entry and the throw. |
| [Stock](DM_m8-stock-spec.json) | 7800 | 18 | Exercise the reg-03 exit and re-entry, then target and throw. Require a wild record at a staged point. Review captures for the wild Pokémon. |
| [Compass](DM_m8-compass-spec.json) | 7800 | 18 | Repeat the stock route and gates with the Compass generation values. |

The new live results are pending. If the numbered leaf loads and the W5R scheduler runs but W5SV still records zero passes, inspect `w5sv_area_seen`. Place mode requires its area-builder observation during Loading. W11 found that guard could miss area entry on another imported route. A lottery draw alone does not establish that W5SV entered its placement scope.
