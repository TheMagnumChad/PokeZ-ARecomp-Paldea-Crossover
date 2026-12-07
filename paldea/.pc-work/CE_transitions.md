# CE · Paldea scene transitions

CE stages 11 reciprocal pairs of Z-A `MapChangeDoor` records. The four Mesagoza pairs link `p1_wrld` and the existing no-plants `p1_msc1` stage at the south, west and east gates and the South Province Area Three connection. The resident outdoor world keeps its existing streaming links. The doorway mechanism comes from Lumiose’s `mj_t1_15` scene. Its GluePlugin carries an explicit destination area and counterpart door, and the counterpart supplies the native `ExitPoint`. Wild Zone admission stays within its existing scene. [BZ source audit](BZ_transitions.md) · [CE generator](CE_transitions.py)

The generator reads the composed BZ positions and reopens the exact locally supplied Violet scene members to check their digests and read yaw. The W4 world frame uses SV world units. Exit offsets point away from the paired contacts in their respective frames. The south entry lands on the city side facing into Mesagoza, and its return lands on the exterior approach facing away from the gate. The original `Pos` pair at Area Three is represented by the same native door template for this data pass. Automatic contact and the `MapChangeC01Manager` perimeter/readmission behavior still need their own native checks. [Private record manifest](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CE/doors-01/manifest.json)

## Story conditions

| SV stopper | CE flag | Coverage |
|---|---|---|
| `common_0215` | `CROSSOVER_CE_COMMON_0215_CLEAR` | South entry. The private replay grants this condition at mount. |
| `common_0225` | `CROSSOVER_CE_COMMON_0225_CLEAR` | Academy entrance. |
| `common_0300` | `FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR` | Academy exit, using the ceremony completion flag identified by W7. |
| `common_0310` | `FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR` | Proposed free-roam gate for the west, east and Area Three exits. Exact stop release remains unverified. |

The private W7 candidate retains all 1,892 existing rows and adds the two explicit completion keys. Ungated directions have an empty requirement. The generator materializes a flag snapshot by leaving a locked record’s arrival point in place and moving its contact and prompt out of reach. The static check covers closed and granted snapshots. W7 event producers for the two new keys and live refresh of the active scene’s gate state remain open. AK’s interim Academy arrival flag does not drive the gates. [W7 mapping](W7_arrival_flags.md) · [AK arrivals](AK_arrival_flags.md)

## Interior coverage

| Route | Destination staged for CE |
|---|---|
| Academy main entrance | Existing `p1_acad` ground-floor lobby and colliders from the retained Academy travel run. Its CE exit is separate from W1’s train and Driver route. |
| Los Platos East and Mesagoza South, West and East Pokémon Centers | Four private floor-and-return placeholders. These are QA stubs at BB’s marker positions. The SV Centers themselves are outdoor services. |
| Zero Gate observatory and Area Zero descent | Two private floor-and-return placeholders. The descent uses the BZ local anchor inside the Zero Gate placeholder. The original cutscene, crater and research stations are outside this stage. |

The generated layer lives at `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CE/doors-01`. It pins the existing W4 manifests, composes a registry with the 125 stock rows and both W4 outdoor rows, and appends seven room rows. Mesagoza has 1,344 model paths under a private namespace so both W4 overlays can coexist. The runner checks the original file digests and hard-links 88,834 sealed non-scene world files on D:. It copies patched scenes and private saves. [Read-only mount precedent](BU_w6c_growth.md) · [Layer manifest](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CE/doors-01/manifest.json)

## Lead replay

1. **`ce-mesa-south-a01`** uses the `p1_msc1` terrain, the south door pair, and a small private collision apron at the BZ inside landing. The replay travels to the exterior approach as setup, walks up to the native door, then walks back from the city side and uses the return contact. This isolates door admission from the known city load stall. [Terrain replay spec](CE_ce-mesa-south-a01-spec.json)
2. **`ce-mesa-city-a01`** uses the same replay with the full no-plants city root. Run after the terrain replay shows both transitions. The retained `w4-mesa-np-02` screenshot at f07900 still shows a loading tip. An exit code of zero or an isolated scene read is insufficient to establish arrival. [City replay spec](CE_ce-mesa-city-a01-spec.json) · [Retained capture](D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/w4-mesa-np-02/data/build/frames/frame_07900.png)

For each replay, review the outside, city and outside control windows and correlate them with the numbered area root and CE door leaf reads. Confirm the return facing and movement tolerance against the captured player. Each spec has 15 captures, stop frame 15300, timeout 2700 seconds and hidden internal input through the existing QA runner. Four synthetic fixture tests, native donor and stage readback, travel table retargeting and both BF lints passed. Native door behavior and round-trip control await the lead’s slot.
