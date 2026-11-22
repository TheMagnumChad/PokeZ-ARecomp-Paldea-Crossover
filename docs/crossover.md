# Paldea Crossover

Open **Open Crossover.cmd** for the native launcher with both titles on its Play page. **Recompile both games** checks both local setups, then creates the Z-A and Violet PC game code in sequence. **Play** starts the selected title from its local build. Game graphics and other resources are read from your own game data. The two titles use separate saves.

1. Copy `crossover.example.json` to `crossover.local.json`. Use a separate local data folder outside both source trees. Keep this configuration private.
2. Build the Windows host using the cached MSYS2 UCRT64 dependencies from this checkout's normal Makefile, for example `make -j4 B=build GENOPT="-O1 -DGUEST_VOLATILE" build/lasrecomp.exe`. Set `za_ucrt` to the toolchain root that supplies its DLLs and compiler. Set `za_python_packages` to the local packages for the generator, including Unicorn, Capstone, and LZ4.
3. Put a fresh prepared copy of the owned Z-A game data in `<data_root>/za/extracted`. It needs `exefs/main`, `exefs/sdk`, and `romfs.bin` or the `romfs` folder. Recompiling Z-A generates and compiles the modules supported by this checkout. The PC library is stored in that private data folder.
4. Set `karpur_root` to a local KarPur installation with its embedded Python, generator, build scripts, runtime, shader translator, and freshly imported Violet data. Set `karpur_ucrt` to its cached compiler and Ninja, with VMA already available. Recompiling Violet generates all supported modules, compiles the full game, and publishes the new build only after success. Game data and the private Violet profile stay outside this checkout.
5. Configure the locally available compatible runtime in `violet_runtime` and integration script in `violet_integration_lua`, then recompile again to play with that integration. The launcher cannot supply the full Z-A gameplay backport by itself. It rejects an absent integration or a changed Violet game or script until the local build matches.

**Setup guide**, **Open config**, and **Open log** open the local instructions, configuration, and action log. Configuration errors name the file to fix. A damaged Violet build record refuses Play and asks you to rebuild.

**Recompile both games** and **Play** hold a local operation lock for their full lifetime. Both build setups must pass validation before either compiler starts; a failed build stops the sequence. The two builds publish separately, so a later Violet failure does not roll back a completed Z-A build. The most recent action log is `<data_root>/za/crossover.log`. A failed Violet build leaves the previously published build in place. Builds use installed tools and the launcher disables release checking.

The same actions are available without the window using `py -3 tools/crossover.py build all`, `play za`, or `play violet`. Individual `build za` and `build violet` commands remain available. Set `PALDEA_PYTHON` to an installed Python 3.11 or newer if your system does not have the Windows Python launcher. Put `--config PATH` before the action to select a different local configuration.

The single build action prepares both titles; the unified world, runtime, and save mapping are still in development. Separate Play routes remain until that integration is ready.
