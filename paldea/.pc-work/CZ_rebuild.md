# CZ. Register service and raid placement spawners

- Claimed by the ChatGPT implementation delegate. Static work only.
- Native proof `w6c-npc-proof-03` established the placement transform registration requirement. CH and CV will use the nine Driver groups on `w6c-04`.
- CV already registered its attendants against stock. CZ will pin both QA generators to the sealed W6C transform member, preserve its rows, and check newly staged scene poses across all nine Driver groups.
- Built new CH private stages `stock-03-gated`, `compass-03-gated`, and `compass-03-open`. The static CH self-test passed for 98 stock and 99 Compass spawners. It checks both scene leaf names and transform rows. The Los Platos spec generator checked both private root patches and both W4 travel tables.
- Built new CV private stages `stock-violet-b5178b370f-02` (62 attendants), `compass-violet-f1a66949aa-02` (65 attendants), and `cv-poco-raid-1s-03` / `cv-poco-raid-5s-03` (one attendant each). Rotation and read-back transform tests passed during each build. Older stages remain on D:.
- Proof-03 and the retained CR arena prerequisite have passing slot receipts. The CH and CV wrappers now reference proof-03.
- Updated the W21 install check to resolve the CH `-03` fixture names. Verified both profile tokens statically.
- Compared each new replay with its held predecessor. The scripted input, seed, captures and stop frame match. Only the placement transform member differs in the sealed replay payloads. The hard-link policy stays enabled and both held prerequisite receipts pass.

## Lead run order

All three pass `BF_spec_lint.py` with Python 3.12. Each uses a 2,400 second timeout.

1. [Los Platos services](CH_ch-los-platos-02-spec.json), 17 captures, stop 13,400.
2. [Poco one-star raid](CV_cv-poco-raid-1s-03-spec.json), 14 captures, stop 15,500.
3. [Poco five-star raid](CV_cv-poco-raid-5s-03-spec.json), 16 captures, stop 16,800.

The new replays await lead execution and visual review. All work here was static.
