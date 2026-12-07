# AJ · TR-W7-2 full-table boot and persistence

After `unified-za-w7-persistence-01` passes, run the four `AJ_unified-za-w7-sv-flags-01-*-spec.json` specs through the ordinary lead slot in this order.

1. `build` relinks the authored host against the unchanged Z-A 2.0.2 library.
2. `boot` uses a hidden copy of the signed Station concourse checkpoint. The native list must hold exactly 1,892 rows, including one instance of each probe key, and all four start false. The private save stays byte-identical.
3. `save` uses the existing Station bench script. The original `SYS_FLAG_TRAVEL_BAG` updater runs first. The hook then calls the stock setter once for `CROSSOVER_DEX_LUMIOSE` and confirms only that key changes. The private Save must authenticate and preserve the ordered party. Review f14320 for the native menu and f14770 or f14900 for Save confirmation before proceeding.
4. `continue` launches a fresh process with the exact released Save. At f02900 it reads Lumiose true and the three controls false. Readback runs with the writer disabled and the private main stays byte-identical.

Both `FSYS_DLC1_POKEDEX_ADD` and `CROSSOVER_DEX_HYPERSPACE` (last FlatBuffer row) are explicit presence and value controls alongside the stock Travel Bag key. Each run requires full native read coverage of `ik_event/bin/flag/system_flag.bin` from the sole provider, `mods/w7-sv-flags`.

- Manifest SHA-256 `275f191fadb5e48caa79663f98523578f8def4698a6b1bf9c0cc072d1e6ee78a`.
- Overlay SHA-256 `9b80acf71e7c39f72f8c263d3cc37ad0ab66224aab0b7eab87981fb812606f2d` (87,008 bytes).

2026-11-30 (integration child): overnight failure causes, fixes and the -02 rerun labels are in `MH_rerun_order.md`.
