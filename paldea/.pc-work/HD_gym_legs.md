# HD production gym replay legs

The ordered queue is `D:/Games/Paldea/temp/hd-ready.txt`. Each line names one spec for a separate private QA process. The 74 controls and paired specs are under `D:/Games/Paldea/temp/hd/`. HD_specs.py regenerates them from the private ET, PG and DK manifests. Run it with the project Python, -B, --stock --doubles skip --w12 03b --tf7 and BX_SV_FIXTURE=1.

Every gym starts by talking to its leader before the test. The pass leg saves. The next process copies that save and sends only Continue, with no travel, test or save inputs. The final leg talks to the leader, fights, saves and requires the badge. The next gym inherits that save in DK first-clear order. Field travel between other legs uses the existing private QA arrival hook at the staged actor position. This tests production triggers while omitting travel between sites. All gates use the stock ET production field with its PG overlay and normal badge prerequisites.

| Gym | Route between initial refusal and reload |
| --- | --- |
| Cortondo | Start with the staff, open both trainer shortcuts, push the olive with the host enabled, require the goal flag, then report. |
| Artazon | Start with the keeper, collect five plain finds and win five Sunflora encounters. Save and check each find separately. Return to the keeper. |
| Levincia | Start the stream, select a decoy, retry with the first correct target, and complete three finds and both trainer battles. Report to Iono. |
| Cascarrafa | Beat the apprentice and return the wallet. Decline the bid, inspect the loss and starting price, then win the auction, collect the tip and report. |
| Medali | Give a wrong four-part order, inspect the regular dish, then retry with rice balls, medium, Fire Blast and lemon. |
| Montenevera | Start the show, allow a defeat, inspect the return, then restart and win all three fights. Talk to the MC and receptionist. |
| Alfornada | Register, miss the first exercise, retry with the staged button sequence, complete both exercises and trainer fights, and report. |
| Glaseado | Start and allow the 90-second timer to expire. Restart, traverse the staged gate sequence and finish. Require both Glaseado pass flags and an inactive timer. |

HD_run.py checks each predecessor's result and save digest before the QA runner copies its save. Each run stores HD-result.json, W25-outcome.json, receipt.json and frame PNGs under the private unified-za-qa label directory. HD-result.json lists the observation, capture paths, checked flag values and save digest. A failure before QA creates a directory writes a preflight result alongside the control. The runner refuses reused QA labels.

A captured result requires the requested frames and authenticated flags. The lead must read the images for refusal dialogue, the decoy, wrong order, auction loss, battle defeat, timeout and the loaded field. In particular, a clear pass flag alone cannot establish a refusal, loss or timeout. The chain has no live results. Camera orientation, dialogue timing, loss timing, battle duration, timed emotion inputs and the straight olive push remain open-loop assumptions. If a transition misses, stop that chain and use a fresh label when recalibrating.

Static verification checked the ET and PG stage identities and file manifests. Every spec received BF_spec_lint.py --deep. The initial spec linted successfully and the 73 dependent specs reported only the expected missing predecessor seed as an error. The longest reported mount path was 257 characters. Per-spec output is in D:/Games/Paldea/temp/hd/lint.json.

The pinned za-mh-14 receipt required by the olive and ESP host controls was absent at inspection. The first host-dependent leg is hd-mushi-roll. This queue requires that host before an end-to-end run. No release or native execution is implied by the queue filename.
