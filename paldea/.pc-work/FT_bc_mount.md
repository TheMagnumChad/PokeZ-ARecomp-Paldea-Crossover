# Paldea BC lighting mounts

The fk-ter and fp-ter specs dispatch through W4T_terrain. Its mount delegated directly to the plain W4 area layer. W4V capture controls used the same plain layer through run_w4_lead_qa. Neither path installed a light selector or profile. W4P recorded zero light reads for fk-ter.

The current W4T2 runner and its FM_poco entry point for er-poco-cliffs-a04 already registered and copied BC4, following the BW4 replay. A mount and an engine read are distinct. Historical ER/W4T2 captures with no observed reads do not establish which profile the renderer used.

The standard capture paths now use BC5 (env_bc_wrld5) on p1_* areas. BC5 projects the Violet sky onto the host lighting data. DQ statically verified the mount. BC6 is a separate native time gate. Set FT_BC=off for a stock-lighting capture. Isolated BW replay runners retain their own profile selection.

## Capture queue

D:/Games/Paldea/temp/ft-ready.txt lists ft-er-off, ft-er-on and ft-ter specs. The two ER controls match at every field except their output labels, including seed, camera input and capture frames. Compare the corresponding frames and check the profile read trace. The FT ER verifier rejects a mismatched BC read set. The terrain spec retains all three fp-ter legs with fresh output labels.

All three specs passed BF deep lint. Both ER controls passed the runner fixture check, and the terrain plan passed W4T native-leg lint. These are static checks. Live colour and profile consumption await capture.

W21 production already applies the staged w11-lighting BC3 profile to the selected W4 registry and mounts env_bc_wrld3.trlgt beside it. The production composition retains that proven profile while the capture runners exercise BC5. W21_install.py --check validated 58 install steps.
