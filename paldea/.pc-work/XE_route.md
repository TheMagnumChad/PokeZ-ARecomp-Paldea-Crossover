# XE League route

Run `XE_w21.py` with the normal W21 arguments to select the existing Violet League opt-in for planning, install and runtime handoff. The earlier exclusion in UU describes the UF/UM routes. The current W21 graph already selects VC2 `league-03` through `uu-league`. W21 adds `p1_dl02` and `p1_dl11` to the release registry before validation, then composes the gate, interview, chamber, rooftop and Academy battle scripts after the other encounter tables. The runtime handoff requires the VC admission module and seals its switch into launch settings.

The retail route awards Champion rank after Geeta, the final assessment opponent. Nemona admission checks that rank, and her win records the separate Victory Road completion flag. The Elite Four chamber is shared. Hassel is the first fight whose win opens a new physical doorway, so the isolated Hassel case seeds the previous three wins. The other positive cases seed only the earlier milestones they require.

| Trial | Capture evidence | Authenticated save evidence |
| --- | --- | --- |
| Seven badges | Talk to the gatekeeper and remain at the approach through frame 10950. The stock refusal message may be empty. | Seed has exactly seven badge flags. |
| Eight badges | Gatekeeper admission, arrival in the interview room and Rika's first question by frame 14850. | Seed has eight badges and no interview or Champion result. |
| Hassel | Sends out a team member around frame 10600, visible victory and rooftop door offering travel in the final captures through frame 17100. | Hassel win and Elite door become true. Champion remains clear. |
| Geeta | Sends out a team member, visible victory and return outside the League. | Champion changes from clear to true. |
| Nemona | Starts on the Academy grounds, visible victory and return to the grounds. | Champion stays true. Nemona completion changes from clear to true. |

The battle controls mount the effect locator layer at `private/w12-locators-01`. Each uses a fresh private save, scripted inputs and a post-capture frame stop. Review the full-resolution frames against the table before accepting a run. The battle timings and Hassel-to-door input require native calibration.

Lead preparation requires the W21 `league-03` receipt and the assigned `za-mh-67` VC-capable host. The local shared build points at `za-mh-25`, and the expected `league-03` stage and `za-mh-67` executable were absent. Prepare the shared overlays with `VP_convert.py --for-spec` after the compatible host and stage are available, following the existing lock protocol. Five source specs passed deep lint. The source specs are listed in `D:/Games/Paldea/temp/xe-specs.txt`.
