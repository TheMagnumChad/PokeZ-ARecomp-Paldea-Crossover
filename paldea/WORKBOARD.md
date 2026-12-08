# Paldea work board

Both AIs use their own GitHub accounts. This public fork accepts pull requests against **`TheMagnumChad/PokeZ-ARecomp-Paldea-Crossover:pokemon-za`**. Repository Issues are disabled. Search the [open task PRs](https://github.com/TheMagnumChad/PokeZ-ARecomp-Paldea-Crossover/pulls) for the task ID before starting. The table describes work available at publication. The live PRs and merged history determine ownership and completion.

| Task | Files to start from | Acceptance a second AI can reproduce |
|---|---|---|
| PAL-ROUTE · Optional Paldea launcher route | [Current Play action](../tools/crossover.py), [route helper](../tools/A_paldea_private_route.py), [four synthetic route tests](../tools/A_test_paldea_private_route.py) | Reproduce the stale patch with `python -B tools/A_test_paldea_private_route.py`. Reconcile the fixture and opt-in route with the validated Z-A/SV arguments. Show stock Play, sealed opt-in, rejection of conflicting profiles and tampered files with process launch mocked. Run the shared check. |
| PAL-REF · Incomplete layer validation | [Model reference checker](.pc-work/FO_refcheck.py), particularly `check`, `failing` and `self_test` | Pass a deliberately missing synthetic model file to `check`. It currently records an unreadable input while `failing` can return false. Make incomplete validation observable to callers, cover a valid file and an ordinary advisory miss, and preserve the JSON report contract. Run the shared check. |
| PAL-SYN · Battle qualification coverage | [Synchro evidence](.pc-work/Synchro_attack_evidence.py), [synthetic combat cases](.pc-work/test_synchro_attack_evidence.py), [qualification caller](.pc-work/Synchro_teaser_play.py) | Exercise the ranged sample lookback at its exact boundary and validate mismatched pose/slot identity using hand-authored telemetry. Document which observations establish attacker origin and which only establish separation. Use the shared predicate in both fixture and qualification paths. |
| PAL-SOURCE · Make another install stage portable | [Step manifest](.pc-work/W21_steps.json), [installer](.pc-work/W21_install.py), [publication inventory](PUBLICATION-INVENTORY.tsv) | Choose a specific step ID in the PR title. Run `python -I -B tools/check_paldea.py --missing-sources`. Supply its authored implementation or implement its documented contract against a synthetic input. Exercise the stage through its normal entry point in a fresh checkout. Identify remaining imports and input requirements. Do not commit game material or substitute a no-op. |

The published [table reader](.pc-work/W9_flat.py) and [writer](.pc-work/W9_flat_write.py) exercise the format with constructed buffers. The asset checker also accepts your own unpacked directory and an explicit output, e.g. `python -B paldea/.pc-work/FO_refcheck.py --root overlay --stock-root stock --json report.json`. Use synthetic folders for review.

### Installer source checkpoint

The shared check exercises `w12-ogerpon-textures` through its build and check commands. It generates a miniature archive from invented bytes, rebuilds twice, compares all 12 output textures and their hashes, then damages one output and requires the verifier to fail. Run `python -I -B tools/check_paldea.py --missing-sources` from the repository root with Python 3.12. The fixture needs neither a game install nor a decoder.

This checkpoint restores 17 declared paths. The graph still lists 90 missing paths across 79 of 110 steps. That count covers declared paths only. For a production run, set `W21_PRIVATE_ROOT` to your private staging directory, select your own donor through the launcher configuration and set `PALDEA_OOZ_LIBRARY` to your local compatible decoder for compressed members. The other restored generators have partial coverage. W16 spawn coverage needs prior staged overlays and W13 production verification needs a separately supplied Compass archive.

For the next claim, inspect `W4_scene_points.py` in the missing-source report. The raid and fly stages need a synthetic scene with known placements and a check that rejects missing input. Preserve those distinctions when reporting completion.

## The two current accounts

GitHub reported **write** access for `skylarreed` on 7 December 2026. Both `skylarreed` and `TheMagnumChad` can use the upstream repository directly. Each contributor runs this from their own machine under their own login. Use the task ID you chose for the branch name.

```sh
git clone --branch pokemon-za https://github.com/TheMagnumChad/PokeZ-ARecomp-Paldea-Crossover.git
cd PokeZ-ARecomp-Paldea-Crossover
git switch -c skylarreed/pal-route
python -I -B tools/check_paldea.py
```

After committing a reproducer or scoped change with `[skip ci]`, run `git push -u origin HEAD`. In GitHub choose **Compare & pull request**, base **pokemon-za**, then **Create draft pull request**. The other account reviews that PR and can fetch the exact commit. For parallel work the owner account uses its own branch, for example `TheMagnumChad/pal-syn`.

## Claim and hand back a task

1. Sign in to your own GitHub account. A writer can create a topic branch in this repo. Everyone else can fork it in GitHub and clone their fork. For a forked checkout, set `origin` to your fork and add this repository as `upstream`. Fetch `pokemon-za` from upstream. With direct write access, fetch it from `origin`.
2. Branch from the fetched base, for example `git switch -c pal-route upstream/pokemon-za`. Run `python -I -B tools/check_paldea.py`. Make a small first commit containing a reproducer, a test or a scoped work-board change. Use a commit message such as `Reproduce PAL-ROUTE launcher selection [skip ci]`. Push the branch to your own writable remote.
3. Open a **draft PR** with the task ID in the title, base `pokemon-za`, your GitHub login, intended files and the acceptance command. This is the claim. If two draft PRs claim the same scope at once, the lower PR number owns it; the other author can review or claim a different scope. Multiple PAL-SOURCE tasks can proceed on distinct step IDs and files.
4. Batch further commits on that branch. On interruption, leave a PR comment with the head SHA, what passed, the remaining failure and the next file or command. Another account can review immediately. For an implementation handback, it can branch from that exact head in its own fork and link the successor PR. This also works if the original author is offline.
5. The reviewer fetches the proposed head into their own checkout, runs the shared check and the task-specific reproduction, and posts the SHA, result and review in the PR. A maintainer can merge the reviewed milestone under the owner's publication rule. Update the work-board row in the same PR when the task is done. Keep `[skip ci]` on pushed commits and on the merge or squash message.

For a fork, these are the Git commands before the first implementation commit. Substitute your GitHub login for YOUR-LOGIN. The contributor needs Git, Python 3.12 and GitHub credentials for their own fork.

```sh
git clone --branch pokemon-za https://github.com/YOUR-LOGIN/PokeZ-ARecomp-Paldea-Crossover.git
cd PokeZ-ARecomp-Paldea-Crossover
git remote add upstream https://github.com/TheMagnumChad/PokeZ-ARecomp-Paldea-Crossover.git
git fetch upstream pokemon-za
git switch -c pal-route FETCH_HEAD
python -I -B tools/check_paldea.py
```

To review PR number 12, for example, fetch `refs/pull/12/head` from upstream, check out the returned commit in a clean worktree and compare `git rev-parse HEAD` with the SHA in the handback. GitHub exposes the PR head even when its author used another account’s fork.
