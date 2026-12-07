This is a historical two-game launcher checkpoint. Its direct private Violet entry still exists and stops at preflight on the removed installation paths. The current crossover uses fresh local game inputs. [Play Native Prototype.cmd](<D:/Games/Paldea/pc-agent-20261114/playable/native-prototype-02/Play Native Prototype.cmd>)

It combines the existing field-capture prototype with a native **Evolve** action in the party context menu. Evolve appears when the selected Pokémon passes the native eligibility check. Confirming closes the menu and starts Violet's normal evolution sequence. Use the game's Back/B input to cancel. A cancelled opportunity remains available after reopening the menu and after saving and restarting.

The build uses a separate persistent copy of the earlier capture prototype's profile. Your original save and the previous prototype are preserved. Both installed games are required, and the launcher refuses to start while another project owns the shared test slot. Save and close within the 60-minute session limit.

For capture, hold **right mouse or Z**, then tap **Left Shift** near a Lechonk or Tarountula. There is one short-range, instant, guaranteed attempt per launch, and the party needs space. It selects the nearest eligible supported wild Pokémon. Save normally: **Space**, **R**, then **E**; wait for the save confirmation.

Hidden integration tests passed for capture input negatives and one complete native catch, plus evolution cancellation, menu reopen, successful retry, and normal saving. Fresh processes read back all 39 checked Pokémon fields exactly. The evolution sequence and save confirmations were reviewed in native renderer captures. No desktop focus or global keyboard/mouse control was used.

The normal level-based evolution route is verified with the level-16 starter fixture. Other condition-specific evolution routes remain unverified. Z-A's native capture odds, ball flight, real-time battles, status/cooldowns and Mega Evolution are still being backported. This build is an intermediate checkpoint.
