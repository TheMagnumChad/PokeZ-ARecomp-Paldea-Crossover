# HK: W12 mounts are hard links, with copy-on-write

*Claude implementation child (T3), 2026-12-01. Static work only: no game launch, lock, compiler or host build. Nothing committed. Sealed stages, -01 and the a22t files are unchanged.*

## Why
`W12_mount.mount` copied every file, so mounting `w12p-trainer-packs-02` wrote 5.12 GB per QA run.

## Changes
- **`W12_mount.py`**:
  - Mounts with `os.link`. It copies only on a cross-volume error (EXDEV / winerror 17), logs `[w12-mount] <mod>: N file(s) COPIED` to stderr and returns `copied` in the report. Any other link error raises.
  - Manifest verification now streams in 4 MB chunks (it used to read the 5 GB tail into memory).
  - New `private(path)`: gives a linked file its own copy before an in-place write.
  - New `guard(root)`: a Python audit hook that calls `private` before any write-open, `os.truncate`, `shutil.copyfile` or `copy2` onto a linked file under `root`. `mount` guards each folder it creates.
- **`za_w12_for_w17.py`, `W5D_native.py`** (they already hard-linked): they now call `guard(target)`.
- **`W17_mount.py`**: calls `private()` before both writes to the personal array, which may be a link of a sealed W12 mod. This also covers runs where W17 is a separate process from the mount.
- No sha pin of these four files was found in the workspace, so they were edited in place.

## Consumer review (writes into mounted trees)
- **Real in-place writer of W12 data:** `W17_mount` (personal array). It is fixed explicitly. AV_regression relied on `W12_mount` copying for exactly this.
- **Already safe:** `AR_apply_icons` (temp + replace), `EA.replace_private` (used by GC), `CU_starmobile` (unlink, then `xb`), and `DT.put_bytes`, CU `record` and the W6C t1 travel tables (`xb`).
- **Layers:** many other layer scripts call `write_bytes` or `copyfile` into the QA tree (BD, BJ, CH, CL, CV, DK, DS, DW, EC, PG, W10*, W20H, W22 and others). They were not edited or audited one by one. They run in the mounting process, so the guard covers them.
- **Runner (`run_unified_za_qa.py`):** its overlay assembly writes new files only (`xb`), and `check_mounted_files` only reads. Unchanged.
- **`W21_runtime`:** a separate install pipeline that does not call `mount()`. Not changed.

## Limits
- The guard works only inside the Python process that mounted. A later script or a subprocess that edits an already mounted tree must call `W12_mount.private(path)` or `guard(root)`.
- It does not see writes by native code, including the game host. The host only reads mods today.
- NTFS allows 1023 links per file. The highest seen today is 68 (`w12-sv-pokemon`) among a 300-file sample. Beyond the limit the mount raises; deleting old QA data trees frees links.
- Directory size totals still count linked files, although they use no new disk space.

## Check
`python -B HK_mount_selftest.py` (synthetic files in `D:/Games/Paldea/temp`): **passed**.
- 10 files mounted with no new inodes.
- 9 write paths each gave the file its own inode, and the source bytes and mtimes stayed the same.
- The untouched file stayed linked.
- The cross-volume fallback copied and logged; another link error raised.

`W17_mount.py --dry-mount` still runs. The real `-02` revision was not mounted here.

## Run spec: a22u
- `W12P_w12p-a22u-spec.json` + `W12P_w12p-a22u.json`: a22t with `w12p-trainer-packs-02`. Listed in `D:/Games/Paldea/temp/hk-ready.txt`.
- `BF_spec_lint.py --deep`: **OK**, with a MAX_PATH warning (250 characters, a W6C placement file).
- By manifest hashes, no `-02` member differs from `w12-sv-pokemon`, and the W6C -20t and W16 layers carry no packed member, so `qa_overrides` should pass.
- Slot time: the mount still hashes the 5 GB revision, and `qa_overrides` hashes about 113,000 mounted files. The 2400 s timeout is unchanged and this time has not been measured.
