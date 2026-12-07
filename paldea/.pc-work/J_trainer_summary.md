# Task J — TrainerData projection

The private projection contains every one of 756 stock Violet and 1,162 Compass rows, in separate source groups and source order. It retains the local trainer ID and ordinal, all six team slots, source-only values, unmapped enums, and exact native real-time move coverage. 616 IDs are shared and 546 are Compass-only. The three duplicate stock ID groups remain separate.

| ID-family hint | Violet | Compass |
| --- | ---: | ---: |
| Route | 471 | 529 |
| Nemona candidate | 38 | 86 |
| Arven candidate | 12 | 16 |
| Penny candidate | 5 | 11 |
| Gym or test | 32 | 64 |
| League candidate | 5 | 14 |
| Team Star | 17 | 52 |
| Blueberry candidate | 33 | 152 |
| Raid-associated | 52 | 88 |
| Other or unjoined | 91 | 150 |
| Typed doubles across all groups | 97 | 420 |

Family hints are prefixes, so they do not establish Gym Test, Academy Ace, Kitakami, Kieran, Carmine or individual Elite Four outcome ownership. Some of those rows may be in Other or Unjoined. Task K tracks event ownership separately.

Violet and Compass show 986 and 4,921 explicit move slots without a matched Z-A real-time record, 5 and 373 item values without a Z-A enum name, and 26 and 105 species slots without a matching Z-A enum name. These are occurrences, not unique IDs. Enum presence is weaker than model or runtime support. Unmapped source-only fields include battle format, gem conversion, data type, strength, trainers' presentation names and popup labels. The private manifest preserves them and unused nested stat, move and size policy values for review. Candidate Plus flags, Mega and last-hand are disabled by default. The candidate does not admit doubles or set native battle ownership.

The authored generator reuses Task F's pinned schemas and released TrainerData authority `bec49995…ed00`. It decodes the exact supplied Compass member with the pinned original reflection. The output is planning JSON under private D:, with `ready_to_mount=false`. Build actual native rows only after the source event is keyed to its exact trainer and the native request and outcome ownership are identified.
