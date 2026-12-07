# VY: visual classes from the scene diff (static, 2026-12-04). Layers unmounted; checker v4 on 85x3+vy74..77: UNREVIEWED 0.
| layer | what | link | notes |
|---|---|---|---|
| vy74-signposts-route | 16 guideboard01 models (23 board roots; 7 are town-board popups) | bk0502 part p1_vwrsg01 | visual only; colliders: temp/vy/signposts-route.tsv (XU). All Paldea: 106 roots/80 models/31 tiles, spec temp/vy/vy74-signposts-all-spec.json |
| vy75-night-lights-route | 14 SV fel_* lights in stock form (LightApplier + FullTimeAnimation node), SV .trlgt copied to light/env/vy75_* (+2 pkcenter textures) | bk0403 part p1_vwrlt01 | 4 picnic lanterns wait for the picnic sets |
| vy76-plan-ruins-route | plan_ter cells 05_01 s/m, 04_02 s/m, 05_03 m: 38 roots incl. ruins and the 05_03 cliff ladder model | bk0303 part p1_vwrpl01 | W4_area_scene build, W4_PLACE_COL=za; unconditional in SV (103 plan cells Paldea-wide) |
| vy77-waterfall-fx-route | 25 waterfall spray points -> stock t4_env_sp05_waterfall01g / 02g | bk0302 part p1_vwrwf01 | kind match only; check scale in a capture |
Sign text chain: popup sheet message_id (board_guide_to_c01) -> SV world/data/event/command/command_data_root (label,
id pairs) -> message/dat/<lang>/script/popup (arrow_guide_to_C01 "To Mesagoza", kanban_t01 "Cabo Poco").
Correction: town boards DO have text (kanban_tNN via world_board popups; the bg_event kanban_*_old lines are unused).
Correction: Z-A has a torch flame, ik_effect/data/field/enviroment/torch_fire/field_torch.ptcl (candidate for SV's 24 torches).
Lights: no time field in any .trlgt (151 Z-A + 6 SV); stock lights are always on (inference: the night look comes from
exposure / PointEnableDirectionalLightRate). xt-glow-01 = emissive surfaces; vy75 = light cast on surroundings: additive.
