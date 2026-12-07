# XA: per-tile navmesh streaming for Paldea: one-page spec (2026-12-04, static; nothing built yet)

## Is Havok's streaming-set type present in Z-A?
**Yes, in the executable; no stock data uses it.** The 2.0.2 main carries these strings:
- the reflection names `hkaiStreamingSet`, `hkaiStreamingSet::NavMeshConnection`, `::ClusterGraphConnection`, `::VolumeConnection`, `hkaiStreamingSetInstance`, `hkaiAnnotatedStreamingSet(::Side)`;
- the member names `meshConnections`, `aSectionUid`, `bSectionUid`, `aConnectionAabbs`, `volumeConnections`, `sectionUid`;
- Havok's `hkaiStreamingCollection` (the source path, `::InstanceTypesBits`, `TtStreamingCollectionMediator::*`);
- the world commands `hkaiWorldCommands::LoadNavMeshInstance` / `UnloadNavMeshInstance`.

So the code is linked in. Every stock trnm has `streamingSets = 0`, and its own TypeCompendium (TCM0) does not describe `hkaiStreamingSet`. A trnm is decoded against its own compendium, so "adding the type" means a DATA change: append the `hkaiStreamingSet` family's type records to OUR file's TCM0 (layouts from SV's 2021.1 TYPE section, re-encoded in the 2022.2 TCM0 form the writer already round-trips for the other types), and fill `streamingSets` per section.

## Design (per tile)
1. **Build** (new file, not yet written: `XA_navmesh_tiles.py`).
   - One trnm per SV section, the 196 sections on the 500 m grid; Paldea has 135 non-empty. Faces are converted exactly as now, but NOT stitched.
   - Each file keeps SV's own `streamingSets` for its pairs: `{aSectionUid, bSectionUid, meshConnections[(face, edge) x2], a/bConnectionAabbs}`. Edge indices are section-local in SV already.
   - Add the compendium records.
2. **Link.**
   - Each tile's `<n>_resident` (NavmeshComponent → trnm) goes in that tile's streamed scene: the bk block under its ConditionalStreamingArea, or a GridStremingGroup like stock `t1_imap`. The scene loader then loads and unloads the instance with the tile. No host code is needed for load and unload.
   - Imaps stay per tile, in the grid scene shape.
3. **Connect.** Havok's streaming collection connects two loaded instances whose streaming sets name each other's section uid, and disconnects on unload. This is stock Havok behaviour, not game code.

## The one unknown, which decides data vs host
How Z-A assigns `sectionUid` to a navmesh instance it loads from a trnm. SV's uid is the ordinal inside its single 196-section file.
- If Z-A takes it from data (the hkaiNavMesh/instance record, or the component), per-file uids are data-only.
- If it numbers instances by load order, the host must set the uid at `LoadNavMeshInstance`. That is a one-hook patch: map trnm name → SV ordinal.

**Probe (next round, if wanted):** split 04_01 / 05_01 into two section files with SV's streaming set between them and mount both. A path request across x = 2500 will either connect (fnprof path-request counts, plus the `XA_navtrace` "distinct" line) or not.

## Middle option without host changes: overlapping region meshes
- Z-A picks navmeshes **by scene, not by position**. Stock t4_01 has 6 navmeshes with identical bounds (`dim_wild_01..04`, `dim_battle_01/02`, x -66..67, z -67..76). They sit under the `t4_01_dim` scene and are switched by state (with `ik_NavmeshGroupActivatorComponent` / `kWazaGimmickNavmeshSwitch`). No stock area loads overlapping meshes at the same time, so coexistence is **unverified**.
- To load by position without the host, each region's resident must sit in a streamed band, as in step 2.
- Overlap costs duplicate memory and can give ambiguous start faces where meshes overlap.
- **Recommendation:** measure vhn-99wm (whole map, 70 MB) first. If it loads in budget there is nothing to stream. If not, take the per-tile route above, which is SV's own design, rather than overlapping regions.
