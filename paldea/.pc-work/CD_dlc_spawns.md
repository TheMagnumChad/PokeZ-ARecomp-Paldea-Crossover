# CD · Spawn coverage and original-layout fixture

The requested Scarlet/Violet encounter layouts and location replays would recreate game content in another engine. This handoff contains a read-only coverage audit and an original-layout fixture instead. The fixture is an authoring input for a new area. Its output includes a registration plan and data rows for inspection.

## W16 coverage

The audit regenerated the key inventory with `W16_spawn_cover.inventory()` and compared it with the retained W16 report. It verified each overlay-backed record’s length and SHA-256 against the sealed manifest and checked that every inventoried key has an exact `wild_single` catalogue stem and a record from the overlay or the stock data.

| Area | Union of species/form keys | Scarlet | Violet | Stock records | Overlay records | Missing keys |
|---|---:|---:|---:|---:|---:|---|
| `p1_dk1b` | 155 | 153 | 153 | 51 | 104 | None |
| `p1_db2b` | 180 | 178 | 178 | 50 | 130 | None |

The zero-gap result applies to W16’s existing encounter inventory. The report SHA-256 is `7031c703a75809880cd13fe5d125bec562b99b3cb5e60fe87faf90111460cdd8`. The v3 overlay manifest SHA-256 is `cc503b311735a5042fb61af23d0db8c2590253915015c77d72c54e80f246b8d2` and the behavior table SHA-256 is `d230cf0c6927461cc9d571ba1bb4c07d1783c69016ab381abda0639c0a978a48`. [Inventory and resolver](W16_spawn_cover.py) · [Coverage report](W16_spawn_coverage.md)

## Original fixture

`CD_spawn_fixture.py` takes an original layout in the shape of `TEST_LAYOUT`. The coordinates are authored directly in the engine’s frame. Each carrier selects its own weighted pool and placement points. The outputs join the proposed `<area>_zone` container and its named spawner leaf to the new WildZoneData, spawner, encounter and transform rows. The plan carries level ranges, time conditions, a weather field and biome metadata. The fixture uses unrestricted weather and the 1% alpha chance with a nine-level increase. Its W5SV table sets a 25–40 m ring, 45 m stale-distance threshold and estimated alive cap of 15. W5SV v3 observes release requests while the native engine still owns removal. [Fixture script](CD_spawn_fixture.py) · [W5SV design](W5SV_design.md#8-v3-host-05-create-position-observer-record-receipt-violet-generation-row-release-observer-static-2026-11-30)

The fixture passed its row-join, timing, alpha, placement-parameter and validation checks through Python 3.12. The manifest and both payloads were read back and hashed. The receipt hashes to `fde4294ed64557a4e576730331d10fd0738a5466f99dad80180ab226ca4b131b`. [Private fixture manifest](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CD/fixture-01/manifest.json)

## Native gate

The fixture is a JSON authoring stage. The named scene graph and native replay remain unverified. W5R zone-05 is still the prerequisite for testing imported-area spawners. Its existing spec passed BF lint with a 254-character mount path warning. [W5R spec](W5R_unified-za-w5r-0501-zone-05-spec.json) · [W5R registration notes](W5R_spawn_registration.md)
