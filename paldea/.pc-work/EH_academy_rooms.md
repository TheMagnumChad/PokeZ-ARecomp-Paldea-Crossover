# EH Academy interiors

EH extends DY city-02 and reuses the reciprocal CE Academy front door in Mesagoza. DU covers gyms and League rooms. DY supplies the Mesagoza exterior and shop rooms. EH supplies the full Violet entrance hall under the existing Academy area ID and 16 additional room checkpoints.

The 17 selected main-game scenes include the entrance hall and its library shelves, cafeteria, three regular classrooms, four dorms including the player's room, battle court, three offices (Director, staff and infirmary), home economics, art and biology rooms, and the school shop. The hall event scene contains the library book markers. The numeric DLC school prefixes belong to other schools.

Violet uses a destination selector inside the school. EH assigns the 16 destinations to distinct source hall markers in sorted order and pairs each with its source room entrance. This assignment is specific to the port. The city-side front door retains its DY/CE location, keys and flags.

Run the stage spec before the return replay spec. Stage checkpoints and converted content go under the private EH directory on D:. The replay mounts DY and EH into the private QA copy and starts the travel route in Mesagoza at the existing Academy door's arrival point. Read the ordered city, hall and city scene loads together with the captures to verify the return and resumed player control.

The check-only fixture decoded 20 room/mesh combinations with zero skipped source faces. It checked the 16 pairs' serialized GluePlugin links, both inherited front-door records and floor support for interior arrivals. The shared source collision reader already permits 4096 items. Both specs passed BF lint. Heavy staging, asset mounting and live traversal await the lead's test window.
