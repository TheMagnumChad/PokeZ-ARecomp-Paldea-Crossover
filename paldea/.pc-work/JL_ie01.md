# JL mainland trainer replay

The IE control selected p1_wrld, sent travel to [2275.193, 72.546, -1165.130], and mounted W6T via W6T_trainers.mount and za_w4_area_layer.route. W6T generated the original arrival one unit east of area01_trainer_sch_infant_m. Both the scene links and the travel area belonged to the legacy world. This establishes a configuration mismatch, not the cause of the camera image.

JL uses the stock tf21 source at private/w6t-03-t1-r2-tf21/overlay. IT_wrlv.py stage retargeted 134 of 661 files. All three declared NPC/court root links resolve inside the new overlay. JL_ie01.py joins them to both composed-world roots using W21_runtime.link_world_root. The spec pins both manifests and retains the IE save, input, captures, W12 and Fix 8/W16. The composed mainland manifest lists w4t, w4c and town.

The placed area01_trainer_sch_boy stands at [2983.6196, 52.094, -900.570]. One unit east, the W4 ground sampler returned 52.094 with and without W4C model ground. Arrival Y is 53.594, using the replay's 1.5-unit lift. The nearest W4Town scene bounds are 81.78 horizontal units away. All nine W4C indices around 05_01 were present. None of their 285336 model triangle bounding boxes intersects the four-by-four horizontal square centered on arrival. These checks cover staged terrain and building collision, not live camera orientation or interaction.

D:/Games/Paldea/temp/jl/jl01-spec.json passed BF_spec_lint.py --deep. Its custom layer is not automatically enumerated by the linter. Independent checks resolved both travel tables, all three scene targets and the original Fix 8 pin. No native mount or gameplay test was run.
