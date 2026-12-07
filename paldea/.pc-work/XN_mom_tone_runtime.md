# Mom follows the player's skin tone at runtime (design for VX; no build)

SV: Mom (tr0880) has ONE model; her .trmmt set `normal`, group `color_skin`, holds 4 choices (frames 300..303) that
set skin, hair, iris, brow and lash colours together. SV picks the choice from the player's chosen skin tone.
Port today: choice 0 baked into tr4113_00.trmtr. Static variants: private/xn-mom-tone-c1..c3 (XN_tone_metal.py
mom k; exact against the converter's own race packs). Skin L/C/h c0..c3: 37/23/37, 55/32/43, 67/30/49, 70/31/40.

## 1. Where Z-A keeps the player's skin choice (to find, one static diff)
- Model side is known: the Z-A player models (ik_chara/model_pc p0 / p2) carry a `color_skin` property in their
  .trmmt (palette rows; AE_player_fit.py reads/writes it, AX_neck_audit.skin_options lists the options).
- Save side is NOT located yet. Method: two private save copies that differ only in the character-creation skin
  tone (made by the user in game, or a QA run that changes only that); flat-diff them (W9_flat schema for the
  player appearance block); the changed field is the palette index. Record offset + schema field in this file.

## 2. Mapping Z-A tones -> Mom's 4 choices
- Read the Z-A player palette's skin BaseColor per option (from the p0/p2 .trmmt rows above) and Mom's 4 face_skin
  BaseColorLayer1 values; map each Z-A option to the nearest Mom choice in CIE LCh (hue weighted with lightness,
  XN_skin_lch.lch). Z-A has more tones than 4: several map to one choice, deterministic table, checked in.

## 3. What selects her variant at load (pick one)
- (a) Launch-time layer (no host code; recommended first): the launcher reads the active save's skin index (from
  step 1), looks up the table (step 2), mounts xn-mom-tone-c<k> after xn-chars-all-03 (c0 = no layer). Same
  template id 4113, only her .trmtr differs, so nothing else changes. Cost: a tone change in game needs a relaunch
  (character creation happens once, before Mom is met, so in practice never).
- (b) Host hook: register 4 Mom templates (4113 + three new ids, delta packs like the race keys: own .trmdl/.trmtr
  over the base model folder) and redirect her npc_asset objectTemplateId at spawn from the save's skin index.
  Needs a host read of the save field and an asset-row hook; only worth it if (a) proves insufficient.
- Fallback for both: until step 1 exists, the user's fixed default (lead is asking) as the mounted layer.
