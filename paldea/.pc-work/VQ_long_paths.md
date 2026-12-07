# VQ94 for VX: where the 259-character path limit lives, and how to lift it (mh-80 or later)

**Why it matters.** A PC-only port should not be bound by Windows' old MAX_PATH. Today, any mounted file longer than
259 characters fails the run.
- **Example:** xt-city-spawns-03's `..._pokemon_spawner_zc010403_/..._zc010403_0.trscn` reaches 264 characters under
  `private/unified-za-qa/vhn-99xvp/data/mods/test-overlay/romfs/`.
- **This PC:** `HKLM\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled` = 0, so no process gets long paths
  unless it uses `\\?\` paths itself.
- **Players:** we must not change that setting on their PCs (it is a global system setting).

## The four places

| # | Where | Today | What lifting it needs |
|---|---|---|---|
| 1 | **Python staging**: VH `overlay()` writes members with `open(t, 'xb')`, plus `mkdir`, `shutil.copy*` and `os.walk` in VH/VP/VX | Plain paths. vhn-99xvp failed here, at the launch guard. | Route every staging write and walk through `VP_junction._long()` (`\\?\` + absolute + backslashes), which VQ_fresh already uses. Python's own manifest is longPathAware, but that only helps with the registry setting on. |
| 2 | **Host mount walk**: `fs.c walk_new()` (`opendir`/`readdir`/`stat` on `char dirp[1200]`), and `add_new_files` | MinGW `opendir` is the ANSI `_findfirst`, which is limited to MAX_PATH even under the UTF-8 code page. The buffers (1100-1200 chars) are not the limit. | Use `FindFirstFileExW` / `GetFileAttributesExW` on `\\?\`-prefixed UTF-16 paths. fs.c already uses `FindFirstFileExW` at line 664 and `CreateFileW` at lines 703/722 for other jobs. |
| 3 | **Host file opens**: `fopen(path, "rb")` on the mounted romfs (fs.c 1117, 2184 and the HostFile open path), and save writes (`replace_file`, `_wfopen` at 775/788) | ANSI `fopen` with the UTF-8 code page: MAX_PATH. | One wrapper, e.g. `host_fopen_long(const char *utf8, const wchar_t *mode)`: convert with `MultiByteToWideChar(CP_UTF8)`, swap `/` for `\`, prefix `\\?\` when the path is absolute and 248 characters or more, then call `_wfopen`. Do the same for `stat` → `_wstat64` and `rename`/`MoveFileExW`. Every `fopen` on a mount or save path goes through it. |
| 4 | **The shared build**: junction trees under `D:/Games/Paldea/shared-build/data/mods/*` (VP_junction), plus the pre-launch `check_mounted_files` | Already uses `_long()` to walk. The check *refuses* paths of 260 characters or more on purpose. | Once 1–3 land, raise `check_mount_length`'s limit (BF_spec_lint, and the VQ_vh_mount_len `LIMIT`) to the new safe bound, e.g. 1000: the host buffers are 1024–1200. |

**Optional extra:** add `<longPathAware>true</longPathAware>` to the host's application manifest, next to the UTF-8
`activeCodePage` the comments mention. I did not check where that manifest is built. It only takes effect where the
user has turned LongPathsEnabled on, so the `\\?\` route in 1–3 is the one that works everywhere.

## Order and checks
1. **Python staging (1).** VP/VX tools: no host rebuild. On its own it moves the failure from staging into the host.
2. **Host (2) + (3)** in one host build (mh-80 or later), with a static grep gate: no `fopen(`, `opendir(` or `stat(`
   on a mount/save path outside the wrapper.
3. **Proof:** a hidden run whose test overlay holds one 300-character member, which `[reads]` must show was read. Then
   raise the lint limit (4).
4. **Until then:** keep names short. XT shortens its spawner names, and `VQ_vh_mount_len.py` plus the deep-lint hook
   (VQ_patches/BF_vh_mount_len.patch) fail such specs at lint time.

**Not checked:** guest-side path lengths inside the game (romfs paths are under 200 characters), the non-fs.c
`fopen` users (main.c 39, exec.c 12: caches and logs, short fixed paths), and the Lumiose project's host.
