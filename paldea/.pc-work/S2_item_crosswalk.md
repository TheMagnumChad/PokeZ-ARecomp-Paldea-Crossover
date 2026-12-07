# Stretch S2 — Violet to Z-A item crosswalk

The cached original TrainerData schemas declare 1,091 Violet item symbols and 632 Z-A symbols. There are 437 exact shared names with identical IDs, 654 Violet-only symbols, and 195 Z-A-only symbols. Those are enum counts. They include symbols whose actual acquisition, stock registration or effect needs separate confirmation. The full Violet symbol lookup is private at `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/S2/item_crosswalk_01.json`.

| Priority family | Violet entries | Z-A exact symbol matches | Integration requirement |
| --- | ---: | ---: | --- |
| Tera Shards | 19, including Stellar | 0 | Register the distinct shard IDs and effects. Mega Shards are a separate Z-A currency. |
| Tera Orb | 1 | 0 | Preserve the original story grant and charge state. Task I has the original orb resource leads. |
| Sandwich ingredients | 58, including five Herba Mystica | 0 | Needs Violet inventory roles, pickup/shop acquisition and recipe effects. |
| Sandwich item | 1 | 0 | Needs the linked cooking and effect lifecycle. |
| Technical Machines | 229 | 171 | The first 171 symbols and IDs match. Validate the actual taught move, compatibility and grant semantics before substituting. 58 source symbols have no stock Z-A symbol match. |

Poké Ball and Potion have direct shared identity candidates at IDs 4 and 17. The exact symbols let the inventory bridge consider native capture and healing paths. Other shared names require their corresponding registered item and effect to support an equivalence claim. The Z-A toolkit's shipped `za_item.fbs` gives `world/exl/item_data/item_data/item_data.bin`, including a typed `TMMove` field. The source-to-target TM move table and recipes are the next useful comparison. Keep unmatched items private and preserve their source keys and counts until the native item consumer is identified.
