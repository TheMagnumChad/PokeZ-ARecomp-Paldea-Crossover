# DC · BD Poco loading stall

`bd-poco-v04` reached the imported area record, zone name, container, leaf and spawner setup. The lead's captures through f6590 still show the loading screen. This investigation compares the retained read trace against the successful W5R control and the BJ Poco route before preparing `bd-poco-v05`.

The BD root read at trace row 1713 (57.345 s). The trace contains all 201 scene paths seen during the successful `w4-ws-long-a02` world replay and four additional scenes for BD. It reads the zone container at 57.355 s and the spawner, waza and field scenes at 81.562–81.571 s. The last named model reads are the palm `.trmsh` and `.trmbf` at 91.317–91.322 s, followed by one Wwise stream read at 91.466 s. The 7,370 named post-root ranges are unique. All 5,698 collider paths and all accessed textures, models and materials also occur in the successful streamed-world replay. Neither trace reads animation graphs or clips, so this trace shows no equivalent to CI's missing-animation pattern. Failed archive lookups before a storage read are invisible to this trace.

## Matched Poco comparisons

| Run | Arrival and result | Scene, collider and texture paths |
|---|---|---|
| `bd-poco-v04` | Poco path junction (2545, 80.908, −925). Draw f3241, setup f4400. Loading in the final capture f6590. | 205 scenes, 5,698 colliders, 658 textures |
| `bj-poco-r05` | Near the Ralts witness (2462.104, 59.942, −1051.820). Draw f3234, setup f4350. Loading at f4700, field rendering by f4991 and textured Poco in the later captures. | The same 205 scene paths, 5,698 collider paths and 658 texture paths |
| `w4-ws-ground-a01` | The exact BD path-junction destination and identical private travel and registry tables. Outdoor rendering resumed by f4746. | The same 201 underlying world scenes, with no BD container or wild leaf |
| `w5r-0501-zone-06` | Monolithic p1_0501 on host-03. Visible field by f3420, with successful native wild spawn evidence. | Five scenes, 922 colliders, 208 textures |

The mounted Poco payload is 2,157,348 bytes for BD and 2,073,460 bytes for BJ. Both have 17 files. The spawner leaf accounts for most of the difference (34,024 bytes and 18 objects in BD, 2,000 bytes and one object in BJ). BD reads five extra mesh/buffer pairs and BJ reads one different pair. There is no extra streamed tile, collider or texture in BD. The runs used nearby but distinct exact destinations, so the leaf delta alone cannot establish the native cause.

The two BD root aliases and both BJ aliases have the same SHA-256 prefix `e3979076b5b8`. Their mounted zone containers also match (`bde454a35c2d`), and the main area registry matches the unmodified successful Poco run. The restored W4 manifest is `a106be6b5371`, with the base root SHA-256 prefix `55d40308f0d7`. Both BD v04 and the new restage pin it. W4V's earlier in-place damage prevented mounting. CC/W4C composition targets a separate area, `p1_wrlv`. The retained W4 stage directory has no `p1_wrlv` stage, and both Poco runs mounted `p1_wrld`.

Zone-06 uses the stock empty group in its zone descriptor. BD and BJ share the same default group descriptor byte for byte. BJ's successful arrival rules out that descriptor as a sufficient cause. The private `ao-spawn-04-violet` candidate preserves the empty-group experiment. The v05 replay uses `ao-spawn-05-violet` to keep the v04 scene payload as the control while testing the longer window.

The evidence establishes an incomplete BD arrival during the v04 observation window. It does not establish a permanent stall or identify a readiness condition. The longer replay tests that distinction. Its late function profile can observe attempts and picks after an earlier setup that falls outside the sampling window. Review the captured species alongside the address samples.

## Lead replays

Both controls leave Poco inputs idle after travel confirmation until f9020, profile f9000–f10400, collect 17 captures through f11650 and stop at f11800. Both specs have an 1800-second slot timeout. The BJ r03 job has no native logs or captures. Use r05 as the retained comparison.

- [BD Poco v05](RR_bd-poco-v05-spec.json) mounts `ao-spawn-05-violet` on host-02. Its Poco and world manifests match v04's original restage byte for byte. The stage check verified 19 Poco files, including both root aliases, and 1,047 full-world files.
- [BJ Poco r06](RR_bj-poco-r06-spec.json) mounts the sealed BJ r05 payload on host-02. The late profile targets the level 6 Ralts witness and uses the same capture schedule as BD.

Both runner preflights and both BF spec lints passed. The copied runners are 2,948, 8,115 and 7,892 bytes. An in-memory summary fixture verified that each runner retains late attempt and picker samples when setup precedes the profile. Native field release and visible spawn remain for the lead to verify.
