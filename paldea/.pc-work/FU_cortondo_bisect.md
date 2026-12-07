# Cortondo layer bisect

All five plans start at the fp-ct plaza coordinates, use the same save and loading inputs, and stop at frame 12000. Inspect the 8800 through 11860 captures for a rendered field and response to input. Record a persistent loading screen separately from a mount error or crash.

| Spec | Change from fp-ct | If the field loads |
| --- | --- | --- |
| fu-a | Repeat fp-ct. DT plaza NPCs are already absent. | The stall did not reproduce on the control. |
| fu-b | Omit the W4C layer, including its file replacements. W4Town's own collision remains. | Implicates W4C or its interaction with the town. |
| fu-c | Omit detail. The staged grass layer was never selected. | Implicates the streamed detail layer. |
| fu-d | Keep the base world, required terrain LOD and W4Town. Omit other optional groups. | If b and c stall, another removed group or a combination matters. |
| fu-e | Use the shared exterior without the FP rewrite of 52 town scenes. | Implicates the FP serialization change if fu-a stalls reproducibly. |

The fp-ct exterior manifest lists lod, water, clod, detail, wmat, w4t, w4c and town. W4Town records NPC holders and doors as inventory. The runner adds the FP scene overlay. The fk-gym runner mounts the shared exterior, DU doors-fk, room assets and contacts-03. Its travel point is about 199 world units away in Z. Its successful load therefore cannot isolate a layer effect on its own. Neither runner selects DT.

For b through d the runner composes selected sealed inputs in a fresh private D: directory at run time. All 52 FP preimage hashes match the sealed town layer. BF_spec_lint.py --deep returned OK for each launcher spec. Its manifest lookup checks the common staged exterior. It does not materialize or validate the three run-time compositions. Gameplay outcomes are pending.
