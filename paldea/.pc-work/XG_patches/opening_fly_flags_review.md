# Opening Fly flag patch review

Home inserts FLY_01 after EK5 commits BEDROOM and before the accepted stair warp. That is the earliest port QA completion proxy located for the original common_0000 initializer. It is later than the original initialization, so production timing still needs the true initializer.

Mesagoza inserts PC_03 and PC_05 at TZ's completed Treasure Hunt assembly, before its city warp. This is a port QA proxy for the post-assembly common_0310 branch. The actual common_0310-equivalent cutscene is absent here. Do not use the CE Tera tutorial flag as a substitute. There is no production-equivalent completion to patch today. Both proxy writes use the existing default-off XG_OPENING_FLY_FLAGS switch. Use them only in a new QA stage until the opening owner binds production completions.

Both patches passed git apply --check and syntax checks after applying the replacements in memory. The existing Los Platos patch still binds the exact available completion. All four commands use the already registered W7 names.
