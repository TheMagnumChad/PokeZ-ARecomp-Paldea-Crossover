# Offline Havok collision conversion inventory

The requested local roots contain container readers and native observation tools. This search found no converter for Violet's `hknpCompressedMeshShape` and `hkcdStaticMeshTree` to the `hknpMeshShape` and `hknpAabb8TreeNode` observed in Z-A. It also found no target Havok serializer, reflection schema or collision cooker.

| Checked | Cached code that applies |
| --- | --- |
| `D:/Games/Paldea/Tera/Tera-Setup` | `tools/vendor/macnativegames/extract_update_romfs.py:60` merges update RomFS data. The bundled tools include hactool and the shader translator. |
| `D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover` | `tools/zaimport/zaimport.csproj:11–12` uses LibHac and ZstdSharp. `tools/za/content_mod.py:248` resolves game archive members and the rest of that tool patches item, shop and evolution tables. |
| `C:/Games/Paldea/KarPur` | `tools/xlate/totk_xlate.csproj` is a shader translator. `tools/calls.py:65–126` and `tools/phases.py:101–147` can help identify native calls and type names from local inputs. |
| Bundled Python libraries and installed .NET SDK/cache | NumPy supports geometry math. The checked site-packages, wheel cache, bounded package metadata and .NET package names yielded no Havok library or collision mesh tooling. |

## Smallest native route to investigate

1. On an accepted Z-A room collider, tie the native loading and static-body registration calls to the already observed collision. Keep an unchanged load as the control. The version-checked native archive hook in `tools/za_patches.py:60–74` identifies the decode boundary. `runtime/services/fs.c:1200–1221` can correlate the resource read. `runtime/fnprof.c:122–141,365–409` can compare the held and arrived windows and record a selected receiver and caller. Archive reads and function entries are discovery evidence.
2. Follow the accepted mesh's native ownership path to find a verified factory that accepts indexed vertices and faces and produces `hknpMeshShape`, including its own acceleration data. A call that consumes prebuilt `hknpAabb8TreeNode` data only identifies the loader. If the native path includes a real builder, verify its allocator, thread and object teardown against an unchanged Z-A sample first. Use the original builder and body-registration path for a single donor mesh, with coordinates and materials derived from that donor's collision data in private staging. A verified native Violet primitive reader would avoid implementing its compressed-mesh decoder.
3. If the target build has only a pre-cooked mesh loader, leave mesh equivalence open. Keep a compatible, unmodified Z-A collider as an isolated floor/wall control while the exact Z-A cook format or an authorized local cooker is established. Swapping tags or reusing topology from another mesh cannot produce a valid target tree.

The inventory used local source and package metadata. It did not inspect game assets, execute binaries or run tests.
