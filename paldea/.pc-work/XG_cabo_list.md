# Cabo Poco Travel Spots

The layer is D:/Games/Paldea/pc-agent-20261114/private/xg-cabo-poco-01/layer.json. It changes the English message behind PLACENAME_p1_poco_crossover_gate to Cabo Poco. Map building fields 2 and 9 join the label to p1_poco_crossover_gate. The tested shared input has a separate, unchanged t1_a1_veil_sg_station -> t1 jump at stock coordinates and p1_poco_crossover_gate -> p1_wrlv. The stage verifies both before changing text and preserves every other message. The prepared file is based on the candidate bank named in the manifest. Compose against the caller's bank through XG_cabo_list.label_pair when a stack uses another revision.

For the XG shared mount use xg-fly-03 plus the XG Cabo overlay. A Nemona stack should keep its encounter-specific landing by changing the dedicated Poco jump only, as za_w4_area_layer.retarget does on its signed input. Drop any older Gare retarget before mounting the label overlay. The overlay rejects station retargets instead of allowing a label change to hide a broken route. No existing VH or shared runner was edited.

Expected QA menu indices from the existing input witnesses are lumiose-open-01 index 2 (third row, two Down) and vq-snorunt-pos-01 index 1 (second row, one Down). The vhn-71d f02330 capture directly shows the Snorunt seed's blank second row with named Gare below. The Lumiose index comes from the proven two-Down route. These are replay inputs, not verified ordering after the label change.

Run spec D:/Games/Paldea/temp/xg-shared/xg-cabo-list-a01-spec.json. Frame 02330 must show Cabo Poco selected and a separate Gare de Lumiose. Frames 03950 and 04500 must show the player on the Cabo Poco ground after one travel. Native list selection and landing remain pending.
