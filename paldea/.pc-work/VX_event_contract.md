# Event-script provider contract (event_ik.blua) — VX, 2026-12-04

Every story helper that adds events (Starfall bases and finale, Arven's finale, the hour-two hand-out, gifts and trades,
Academy staff, Centers, Titans, ...) follows this, so all of them compose into ONE event_ik.blua.
Tool: `.pc-work/VX_event_compose.py` (graft mode: each provider's entries become one child function with its own
constant table; the 255-constant limit no longer binds).

## 1. Never ship event_ik.blua in a layer's romfs
- `script/lua/bin/release/event_ik/event_ik.blua` is compiled Lua: no row merger exists, and two copies cannot be
  combined by the registry. A layer that ships it under `romfs/` is blocked at ingest (collision with the opening's
  proven copy) or, if forced, silently drops every other provider's events.
- Ship instead, OUTSIDE romfs, in your layer folder: `event-provider/event_ik.blua` (your full compiled script, built on
  the base below) and `event-provider/provider.json`:
  ```
  {"provider": "<layer name>", "base": "opening" | "stock",
   "base_sha256": "<sha256 of the exact base file you built on>", "keys": ["<every dispatch key you add>"],
   "owner": "<helper>", "note": "<one line>"}
  ```
- base "opening" = the opening's script as served (today `ek5@c87b927395`, sha256 fe65335b1d7f36d7...); "stock" = the
  game's own script. Build on the opening unless your emitter only works on stock.

## 2. What your script may change relative to its base
- Dispatcher entries (PokemonCenterEvent, prototype /6340): ONLY as blocks your emitter PREPENDS (W25C_menu / CH_native /
  HC_shop_menus style: header GETI R7 R0 7; SELF; CALL; then EQK R7 K[key], JMP miss, body, RETURN0). Its code must end
  with the base's dispatcher code and its constant table must start with the base's table. Bodies may use upvalue 0
  (_ENV) only, end in RETURN0, and must not use RETURN/RETURN1/TAILCALL/CLOSURE/VARARG.
- Any other function: replaced whole. It must still hold what the base had when another provider also touches it:
  two providers changing the same function differently are refused.
- No added or removed functions (the prototype tree shape stays the base's).

## 3. Dispatch keys
- `<OWNER>_<area>_<event>` in capitals plus underscores or the W25C form `W25C_<owner2>_<event>`: OWNER is your helper
  tag (XD, XB, CH, HC, WJ, XT, XG, ...). Never reuse another provider's key or one of the opening's
  (W25C_ek_*, W25C_rf_*, W25C_vs). The composer refuses a duplicate key, naming both providers.
- List every key in provider.json `keys`; the composer cross-checks them against your blocks.

## 4. Check yourself before handing over (static, seconds)
```
python -B VX_event_compose.py compose D:/Games/Paldea/temp/<you>/event_ik.test.blua <opening> \
       <you>=<layer>/event-provider/event_ik.blua@<your base file>  [other providers=...]
```
- Exit 0 prints the composed sha256; "REFUSED: ..." names the conflict. Include the opening plus every provider already
  in the composed layer (list in .pc-work/VX_event_providers.json once it exists; VX keeps it).

## 5. Registry: one composed provider of the file
- VX builds ONE candidate layer per composition, `vx-event-compose-NN` (romfs/script/lua/bin/release/event_ik/event_ik.blua
  = the composed file; `event-provider/compose.json` lists base + providers + their shas), registered with
  `"base": "proven:current"` and the rule `{"vx-event-compose-NN": {"over_files": {"ek5": ["script/lua/bin/release/event_ik/event_ik.blua"]}}}`.
- Provider layers stay in the registry for their other files; their event-provider/ folder is a sidecar
  (`"sidecars": ["event-provider/"]`), never served. A provider whose romfs still holds event_ik.blua is refused at
  ingest; pair it with nothing that ships the file.
- A new or changed provider = recompose -> `vx-event-compose-(NN+1)`; the previous layer retires. Promotion carries
  the composed layer like any other.
