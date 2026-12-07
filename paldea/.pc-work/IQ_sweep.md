# IQ results sweep

From the first w6c-yng1-a22e line through the observed queue tail (mh-17t), seven RESULT entries matched the requested filter. The named W24h, GI2 and other example groups had no matching RESULT in this interval. No matching run supplied frames for a contact sheet.

| Label | Result | Reason/readout | Sheet file |
|---|---|---|---|
| paldea-unified-za-w12p-a22u | Failed | Preflight found no za-mh-17 build with the required W12P filesystem merge. Run skipped. | — |
| paldea-unified-za-w12p-a22t | Failed | Same W12P prerequisite. Run skipped. | — |
| paldea-unified-za-w12p-a22v | Failed | Same W12P prerequisite. Run skipped. | — |
| fk-ct-fo1 | Failed | Preflight required a built and smoke-tested za-mh-17 host. | — |
| fz-bi | Failed | Preflight required a built and smoke-tested za-mh-18 host. | — |
| fz-sp | Failed | Same za-mh-18 prerequisite. | — |
| fk-all-st | Passed | Staging only. Child log reports 100 tiles each for detail, W4T and W4C, and 27 town parts, with zero failures in each group. Empty run_specs. No per-label QA directory, frames or gameplay verification JSON. | — |

Sources are the RESULT lines in D:/Games/Paldea/temp/lead-t3-q4.log and the corresponding private/runs/&lt;label&gt;/child.log files.
