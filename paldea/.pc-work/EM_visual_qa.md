# EM visual QA of passed world runs

None of the four SV-targeted runs earns visual acceptance. The observations below use saved frames under each run's `data/build/frames/`. Layer assignments are hypotheses. The Lumiose control establishes how Z-A renders its own world. A matched SV viewpoint is still needed to verify source scale, object placement and 1:1 appearance. Sparse stills cannot settle pop-in.

| Run | Verdict | Frame evidence | Likely layer |
|---|---|---|---|
| bw-grey-on-04 | issues | `frame_08800.png` shows a nearly uniform lavender-grey hillside, with only two palms breaking the skyline. In `frame_10400.png` the fine ground pattern stretches into long diagonal streaks on the steep right wall. | W4T terrain material and texture projection. Check BC lighting after resolving the material. |
| bw-violet-on-04 | issues | At the same viewpoint in `frame_08800.png`, the entire slope is teal while the sky, avatar and palms closely match the grey run. In `frame_10400.png` the green ground pattern continues up the cliff and stretches sharply. | W4T terrain material first. The matched views localize most of the colour change to the ground. BC lighting alone would leave the stretching unresolved. |
| w4v-grass-poco-a01 | issues | `frame_08800.png` is black. `frame_09510.png` shows a Lumiose Pokémon Center opening onto a city street. `frame_10950.png` and `frame_13400.png` show its counter and brochure racks. The sample provides no view of Poco Path grass. | W4V grass evaluation is blocked by route or capture coverage. Grass rendering itself is unassessed. |
| w4c-cave-0102-a01 | broken | Dark and brown planes fill `frame_08800.png`. In `frame_11470.png` and `frame_13970.png` the HUD is legible over nearly identical red and blue slabs and horizontal black slivers. The avatar, cave floor and passage are all obscured. | W4C cave placement, camera intersection or collider geometry are candidates. The slivers alone cannot distinguish intersecting faces from gaps. |
| w8-b07-j | native-looking | In `frame_02900.png`, individual grass tufts sit inside edged beds beside distinct cobbles. In `frame_04548.png`, pavement, curb, bench and Pokémon Center meet at believable heights relative to the characters. | Lumiose comparison only. |

## Priorities

1. Inspect the W4C cave spawn and camera against the visible mesh and collider. Establish a clear entrance-to-interior view before assessing cave materials.
2. Correct W4T material selection and mapping on steep slopes. Compare both lighting variants against the same SV cliff and level-ground viewpoints before adjusting BC lighting.
3. Verify the Poco Path destination and obtain ground-level W4V frames with a recognizable landmark. Use a continuous approach to check LOD/CC seams and pop-in, and matched SV views to check missing objects and scale.
