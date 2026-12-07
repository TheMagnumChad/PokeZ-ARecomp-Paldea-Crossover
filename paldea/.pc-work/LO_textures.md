# LO W18 texture recovery

The LH and unified W18 specs now resolve all model references. The 35 original misses were owned by 21 materials in the legacy W12 overlay and represented 27 distinct texture files. Every affected material was under `ik_pokemon/data/<species>/<model>/`. No W18 custom-form materials were implicated, so no mod archive changes were needed.

`FP_w12.recover` extracted the 27 textures from the local SV copy into the new private `w18-w12-textures-01` overlay. All 27 match GE byte for byte. The W18 runner mounts the overlay and the deep linter reads its manifest. Existing W12 stages and pins were left intact.

`W18_custom.py` checks coverage after the form loop, including with `--only mega_flygon`. It stages and seals the texture overlay if absent and checks coverage without rewriting it once sealed.

| Model folder | Material | Missing texture |
| --- | --- | --- |
| `pm0249_00_00` | `pm0249_00_00.trmtr` | `pm0249_00_00_body_c_nrm.bntx` |
| `pm0249_00_00` | `pm0249_00_00_rare.trmtr` | `pm0249_00_00_body_c_nrm.bntx` |
| `pm0419_00_00` | `pm0419_00_00.trmtr` | `pm0419_00_00_body_a_alb.bntx` |
| `pm0477_00_00` | `pm0477_00_00.trmtr` | `pm0477_00_00_body_lym.bntx` |
| `pm0477_00_00` | `pm0477_00_00_rare.trmtr` | `pm0477_00_00_body_lym.bntx` |
| `pm0586_11_00` | `pm0586_11_00.trmtr` | `pm0586_11_00_body_a_alb.bntx` |
| `pm0586_11_00` | `pm0586_11_00.trmtr` | `pm0586_11_00_body_b_alb.bntx` |
| `pm0586_11_00` | `pm0586_11_00_rare.trmtr` | `pm0586_11_00_body_a_rare_alb.bntx` |
| `pm0586_11_00` | `pm0586_11_00_rare.trmtr` | `pm0586_11_00_body_b_rare_alb.bntx` |
| `pm0917_11_00` | `pm0917_11_00.trmtr` | `pm0917_11_00_body_a_alb.bntx` |
| `pm0917_11_00` | `pm0917_11_00.trmtr` | `pm0917_11_00_body_c_alb.bntx` |
| `pm0917_11_00` | `pm0917_11_00_rare.trmtr` | `pm0917_11_00_body_c_alb.bntx` |
| `pm0950_00_00` | `pm0950_00_00.trmtr` | `pm0950_00_00_body_c_alb.bntx` |
| `pm1018_00_00` | `pm1018_00_00.trmtr` | `pm1018_00_00_body_a_alb.bntx` |
| `pm1018_00_00` | `pm1018_00_00.trmtr` | `pm1018_00_00_body_b_alb.bntx` |
| `pm1018_00_00` | `pm1018_00_00_rare.trmtr` | `pm1018_00_00_body_a_rare_alb.bntx` |
| `pm1084_00_00` | `pm1084_00_00.trmtr` | `pm1084_00_00_body_a_alb.bntx` |
| `pm1084_00_00` | `pm1084_00_00.trmtr` | `pm1084_00_00_body_b_alb.bntx` |
| `pm1084_00_00` | `pm1084_00_00_rare.trmtr` | `pm1084_00_00_body_a_rare_alb.bntx` |
| `pm1084_00_00` | `pm1084_00_00_rare.trmtr` | `pm1084_00_00_body_b_rare_alb.bntx` |
| `pm1089_00_00` | `pm1089_00_00.trmtr` | `pm1089_00_00_body_a_alb.bntx` |
| `pm1089_00_00` | `pm1089_00_00.trmtr` | `pm1089_00_00_body_b_alb.bntx` |
| `pm1100_00_00` | `pm1100_00_00.trmtr` | `pm1100_00_00_body_c_alb.bntx` |
| `pm1100_00_00` | `pm1100_00_00_rare.trmtr` | `pm1100_00_00_body_c_alb.bntx` |
| `pm1102_11_00` | `pm1102_11_00.trmtr` | `pm1102_11_00_body_01_alb.bntx` |
| `pm1102_11_00` | `pm1102_11_00.trmtr` | `pm1102_11_00_body_01_nrm.bntx` |
| `pm1102_11_00` | `pm1102_11_00_rare.trmtr` | `pm1102_11_00_body_01_nrm.bntx` |
| `pm1120_11_00` | `pm1120_11_00.trmtr` | `pm1120_11_00_body_a_alb.bntx` |
| `pm1120_11_00` | `pm1120_11_00.trmtr` | `pm1120_11_00_body_b01_nrm.bntx` |
| `pm1120_11_00` | `pm1120_11_00.trmtr` | `pm1120_11_00_body_c_nrm.bntx` |
| `pm1120_11_00` | `pm1120_11_00.trmtr` | `pm1120_11_00_body_d_prb.bntx` |
| `pm1120_11_00` | `pm1120_11_00_rare.trmtr` | `pm1120_11_00_body_a_rare_alb.bntx` |
| `pm1120_11_00` | `pm1120_11_00_rare.trmtr` | `pm1120_11_00_body_b01_nrm.bntx` |
| `pm1120_11_00` | `pm1120_11_00_rare.trmtr` | `pm1120_11_00_body_c_nrm.bntx` |
| `pm1120_11_00` | `pm1120_11_00_rare.trmtr` | `pm1120_11_00_body_d_prb.bntx` |

The LH deep lint returned `OK`. The unified spec deep lint emitted only its two pre-existing used-label errors. The full reference checker reported zero missing references and zero unreadable files for each original spec. The recovery hook was exercised directly twice. The W18 rebuild and native runner were not executed.
