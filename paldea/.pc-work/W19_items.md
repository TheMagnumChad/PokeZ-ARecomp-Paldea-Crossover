# W19 item slots and Bag presentation

W19 builds on BI's SV-to-Z-A crosswalk. The retained Violet 4.0.0 reference maps 543 items. It preserves 535 stock Z-A 2.0.2 rows and adds 307 at IDs 2690–2996. The Bag allocation readback uses the authenticated Lumiose QA seed. [BI item mapping](BI_items.md) · [W19 reference manifest](D:/Games/Paldea/pc-agent-20261114/private/w19/items-02-violet-reference-1146d59de12a57b4/manifest.json)

| Item family | Added | Reused |
| --- | ---: | ---: |
| Tera Shards, including Stellar | 19 | 0 |
| Herba Mystica | 5 | 0 |
| Tera Orb and DLC key items | 39 | 0 |
| Held items | 107 | 70 |
| Evolution items | 26 | 20 |
| TMs | 109 | 120 |
| Balls | 2 | 26 |
| Total | 307 | 236 |

`W19_item_map.json` is keyed by decimal SV item ID. Read `za_item` for the destination. `W19_item_slots.json` contains the additions and their native pocket, donor and icon fields. Reused items take their display and behavior from the existing Z-A row. Each new row has a distinct sort order after the existing entries in its pocket. The canonical output table is `world/exl/item_data/item_data/item_data.bin`.

## Balls

| SV ID | Z-A ID | Mapping |
| --- | --- | --- |
| 1–16 | Same | Stock Ball rows from Master Ball through Cherish Ball |
| 492–499 | Same | Stock Ball rows from Fast Ball through Sport Ball |
| 576, 851 | Same | Dream Ball and Beast Ball |
| 500 | 2995 | Park Ball. Bag row cloned from item 4. |
| 1785 | 2996 | Strange Ball. Bag row cloned from item 4. |

The two additions have item-table pocket 4, category 1 and quantity cap 999. The known save encodes the same pocket as 1. Their state is `requires_ball_handler`. The donor row supplies the Bag layout. Native dispatch also needs a row in `plib_ball_conversion_array.bin`. Slot 2996 can use a forward alias to stock Strange kind 27. Slot 2995 needs a separate kind to keep a distinct caught-record identity. The lead replay will check selection, quantity, throw, catch and reload. [CB ball dispatch](CB_tm_balls.md#ball-identity-and-behavior)

## TMs and W20

W19 reuses 120 existing Z-A TMs by taught move. Of the 109 added TM rows, 32 already point to enabled stock moves. With the matching W20 moves-02 table, the following ten rows move from `requires_move` to `requires_teaching_validation`. The other 67 retain a zero native teaching field. Omit `--moves` for a layer that uses stock move tables, in which case all 77 unavailable moves retain zero. [W20 moves-02](BS_moves.md)

| SV TM | SV item | Z-A item | Move ID | Move |
| --- | ---: | ---: | ---: | --- |
| 006 | 333 | 2864 | 184 | Scary Face |
| 015 | 342 | 2867 | 522 | Struggle Bug |
| 021 | 348 | 2872 | 884 | Pounce |
| 026 | 353 | 2873 | 342 | Poison Tail |
| 040 | 367 | 2879 | 314 | Air Cutter |
| 053 | 380 | 2890 | 684 | Smart Strike |
| 100 | 2160 | 2904 | 349 | Dragon Dance |
| 186 | 2246 | 2940 | 667 | Petal Blizzard |
| 206 | 2266 | 2953 | 572 | High Horsepower |
| 219 | 2279 | 2960 | 806 | Skitter Smack |

Before enabling grants, compose the per-form compatibility vectors in `personal_array.bin` and verify the teach screen offers the intended move and eligible species. Check refusal for an incompatible recipient and confirm the learned move survives a private reload. Compare the TM quantity and repeat use with a stock Z-A machine. [CB teaching path](CB_tm_balls.md#tm-teaching)

## Names, descriptions and icons

The source message index is the SV item ID under `message/dat/<language>/common/`. The destination is the Z-A item ID under `ik_message/dat/<language>/common/`. `itemname` and its five grammar variants use `ITEMNAME_NNN`. `iteminfo` uses `ITEMINFO_NNN`. All 77 Z-A pairs across 11 languages round-trip via W17. The retained Violet dump has the equivalent 70 pairs across 10 languages. Its `LATAM` path has no dedicated pair in this probe. Select that locale's fallback explicitly in any future source-backed localization pass. [Message codec](W17_msg.py)

The slots list records source members under `appli/tex/icon_item` and destination members under `ui/tex/icon_item`. All 215 distinct icon references used by the 307 additions resolve in the retained Violet dump. The destination uses `item_NNNN/item_NNNN.bntx`. The validated input format is one 160×160 BC7 texture with one mip, block height 2 and a 40,960-byte tiled payload.

The numeric stage contains the table and crosswalk. To stage authored presentation, put `text.json` and `icons/` in a private D: directory and pass `--original-content` to the generator. The JSON keys select new SV IDs, with one object per language and seven bank entries of `[text, flag]` per language. Supply a native-format icon named for each destination slot, such as `icons/item_2995.bntx`. W19 preserves existing message rows and checks the generated pairs and icon metadata. The retained reference contains the numeric layer. The Bag replay builds two authored presentation samples in memory. Full localized SV presentation and native icon display remain open.

## Stage and check privately

Run from the workspace with the pinned Python 3.12. `--check` defaults to the retained D: reference dumps and builds in memory. Run the fixture test independently of the private data.

```powershell
$py = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $py -B .pc-work/test_W19_items.py
& $py -B .pc-work/W19_items.py --check
& $py -B .pc-work/W19_items.py --check --moves 'D:/Games/Paldea/pc-agent-20261114/private/w20/moves-02'
```

For an owned setup, pass `--config` with the private launcher configuration that selects Z-A 2.0.2 plus DLC and Scarlet or Violet 4.0.0 plus DLC. Run with `--check` first. Run without `--check` to publish the deterministic stage under `D:/Games/Paldea/pc-agent-20261114/private/w19/items-02-<edition>-<manifest prefix>/`. `--reference` selects the retained QA pair for a private reference stage. `--inventory-only` prints the full manifest without staging.

The private mount is `mods/w19-sv-items/romfs`. Use `--base-romfs` to supply the active composed table and both members of any overridden message pair, for example when including W18. Lift shared members into one prepared provider while keeping each layer's disjoint files. Mount one item-table provider and one provider for each message path. The stage refuses occupied item IDs and non-appendable item-table order. A W20 join requires the matching moves-02 payload mounted as well. The current BR Play contract accepts W20 moves-01, so the moves-02 join is available for private QA and needs an updated production receipt contract before promotion. Keep all release data and manifests on D:. [Layer contract](BR_stack.md)

## Lead Bag check

The [lead slot spec](W19_bag_spec.json) uses the [scripted plan](W19_bag_plan.json), the W18 Lumiose seed pattern and the existing hidden, muted Z-A runner. It keeps one stock ball as a control on the disposable Bag page and seeds item 2995 at quantity 2 and item 2996 at quantity 3. The fixture generator verifies the original save's authentication, edits the independent copy's Bag and verifies the edited payload. `W19_bag.py --check` builds the entire fixture in memory from D: and reports its hash. [W18 QA seed pattern](AS_w18_mega.md) · [Earlier Bag display spec](story-violet-reference-retained-field-menu-map-spec-01.json)

Review the 16 renders through f8000 for the stock ball, `QA Coral Token` with a coral square and quantity 2, and `QA Azure Token` with a blue square and quantity 3. Highlight each entry and check its authored description. Compare exact name/icon member reads when the trace exposes them. If the ball pocket is reached later in the tab sweep, use that capture to retime the two Down presses and rerun with fresh slot and QA labels. A trace entry alone is insufficient to pass display. The plan uses no item and issues no Save command. The first native run will establish menu timing, row presentation and icon override behavior. TM teaching and Ball behavior require separate gameplay checks.
