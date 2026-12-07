# VY: far view from the court, SV vs ours (static; inference marked)

SV (read from the player's Violet copy, W4V_water / W4D docs):
- Sea: objects_un_sea01, a 100 km plane at y 27 (x -47500..52500) in field_main's resident_env, always loaded; lakes/rivers
  objects_un_water01 also resident. Horizon: the env's fog + sky.
- Far scenery: every area's 'l' (1870 units) and 'xl' (3135) streaming bands cover the whole map, so distant cliffs, sea
  stacks and town silhouettes are effectively resident; place 'm' bands (~660) carry closer sets (Mesagoza's c01 'm').
Ours:
- Sea: the same ocean plane + 97 tile waters in p1_wrld_wtr, ALWAYS loaded (world coordinates). vy28's floor is a clone
  inside that always-loaded scene, built from the ocean plane's own triangles; vy30 rewrites every sea water mesh.
  -> both fixes are global, not pinned to the court: they hold one tile north or anywhere else.
- Distant ground: 100 W4 LOD tiles (CombineLOD), always loaded -> global.
- Far scenery: SV's clod/l/xl sets were converted into each tile's p1_cwr / p1_vwr, which stream with that tile's
  l-scene group (+-600 box; 300 with vy5 'split'). So distant cliffs/stacks/silhouettes exist only inside the 3x3
  window around the player, where SV shows them map-wide (inference from the band radii). Moving north re-centres the
  window (it follows the player); nothing of the far view is pinned to the court.
- The "floating" landmass (inference, not identified in a frame yet): a far object or LOD tile seen across open sea
  whose base sits on untinted water (82f/82t: the open sea drew no depth colour, so seabed/base edges read as hanging
  over a pale strip). If 85c2/86c2 tint the open sea, the base meets coloured water; if it still floats, it is a far
  clod set outside the window or a LOD tile skirt: capture f09500/f10200 decides.
Court-pinned pieces in the current stacks (all streaming/teaser, not far view): vy5 res (court ground resident),
vy-overlay surface-first scenes (0300..0502), vy59 grass cells (court tiles), vy51 far-ground (court 3x3 l-scenes).
Not built (no pinning to fix). Optional SV-parity step for the horizon: move the p1_cwr far sets of all tiles into the
always-loaded far part (SV's l/xl behaviour); size it first (all tiles' cwr ~ 0.24k models, 14 MB at the court).
