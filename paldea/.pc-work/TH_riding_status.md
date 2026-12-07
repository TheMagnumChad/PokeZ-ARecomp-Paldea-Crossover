> Publication excerpt. The full project record is retained locally.

# TH riding status

## Native evidence

| Receipt | Result | Frames |
|---|---|---|
| `paldea-ja-ride-b02` | Setup reached an unterminated string in the then-current MH builder. | None retained. |
| `paldea-ja-ride-b02r` | Carrier stage could not read the mounted `p1_wrlv.trscn` root. | None retained. |
| `paldea-ja-ride-b02s` | Same missing area root in its fresh QA directory. | None retained. |
| `ja-ride-b02t` and `lv-ride-*` | Plans found. No corresponding native run receipts or frame directories found. | None to inspect. |

The earlier W8 native replays established the movement patch's R toggle, climb and jumps. The separate JA ride-form carrier and seated attachment, SV rider pose through ground transitions, dash gain and restoration after dismount still need native evidence. The Violet Titan flag read and SV camera behavior also remain open.

## Next replay

The fresh plans pair the LV travel route with JA revision 2, which activates the b02 rider graph in all seven layers. The current JA runner mounts the W4 area and travel tables first, then the ride forms, carrier links, SV rider clips and JG graph. A focused private staging run mounted both area roots, both travel tables and all riding overlays through that pipeline. Both roots round-tripped and the sealed originals kept their hashes. The longest projected QA path is 234 characters in the focused mount and 242 in the full W4 inventory. The newest installed ride host is `za-mh-25`, built by the passing `mh-25b` job.

- `th-b1` and `th-b0` are matched Miraidon runs. The first opens dash through the QA override and the second uses the seed's flags. `th-a1` repeats the open run with Koraidon.
- Captures bracket R mount, seated idle, entry to move, ZR engagement and release during continuous forward input, return to idle and R dismount. Check seat contact and carrier identity at each phase. Compare ground displacement between the matched Miraidon runs. The graph selects its dash clip from `move`, so a dash-write marker alone cannot establish the animation.
- The profile spans presents 11475–12775 and samples the two known graph feeds. All three plans passed LV input rules and BF deep lint.
- The ground replay uses the current Z-A camera. TH2 found Violet's separate field camera table and recorded its defaults below.

## TH2 host checks

The old allowlist ended at mh-40. The ownership audit now follows the registered MH lineage to mh-25, including the mh-39 variant of mh-35. Each carrying manifest must list JA as the sole owner of `0x29a1644` and exactly once in each shared chain. The audit still requires the original inner chains on mh-24. The tm-stock addition inherits JA's claims through mh-40.

