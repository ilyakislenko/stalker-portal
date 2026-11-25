# S.T.A.L.K.E.R. × Portal 2

A mod for **S.T.A.L.K.E.R.: Shadow of Chernobyl** on [OGSR Engine](https://github.com/OGSR/OGSR-Engine) that brings
Portal 2's mechanics into the Zone.

- **Long Fall Boots** (a belt artefact): no fall damage.
- **Portal Gun** with Portal 2's viewmodel and sounds: blue and orange portals, a live view through them (a second
  render pass) in which you see yourself and the other portal (a portal inside a portal, like Portal 2), portals
  that lie flat on the surface they hit.
- **Walking through portals like in Portal 2**: the surface inside a portal is a hole for the body, so you walk into a
  wall portal, can stand half inside it and fall into a floor portal; you are moved the moment your eye crosses the
  portal, so between two wall portals there is no jump at all. The view turns with the portals and its roll
  straightens out, as in Portal 2.
- **Everything goes through portals**: the player (momentum kept), bullets, RPG rockets, grenades (with Portal 2 style
  funnelling), physics objects, NPCs, mutants and corpses. Whatever stands on a floor portal falls in.
- **Recon drone** (a backpack item, engine patch E45): sent where you look, it hovers there with its camera on a mini
  screen in the top right corner; set down at a point, it lies there and keeps transmitting; it flies back into the
  hand. Flown by hand it is a real quadcopter: in the normal mode the mouse turns it and tilts its camera and W/S/A/D
  fly it where you look; in acro mode (engine patch E48) thrust along its own up, gravity, drag: flips, rolls, upside
  down, power loops, with the main view on its camera rolling with it. Both under an FPV goggles'
  display designed in After Effects (engine patch E49 hides the game's own HUD meanwhile): the horizon and pitch
  ladder on the world, compass, speed and height tapes, battery and its voltage, link quality, distance and the arrow
  home, throttle, flight time. Its battery drains with the throttle and charges in the backpack; its link fades with
  distance and through walls. It is never lost: low on charge it flies home by itself, and U brings it back from
  wherever it is.
- **A car to drive** (the game's own Niva, engine patch E46): F on the car gets in, W/S/A/D drive, Space is the hand
  brake, F gets out. Crashes dent it but never blow it up; bullets and grenades still can.
- **A motorbike** (engine patch E51), for now a junk one welded from the game's own parts (the Niva's wheels, a
  jerrycan for a tank): it keeps upright by itself, leans into its turns, stands on its stand when you get off. Its
  chase camera keeps level.
- **A dashboard while driving** (engine patch E52): a worn Soviet instrument cluster at the bottom of the screen - the
  speedometer with a digital readout, the tachometer with the trip meter, the fuel gauge, the gear (N, R, 1-4) and
  lamps for the hand brake, the headlights (L), the ignition and damage; the bike's plate is rusty with cracked glass.
  For the first 10 s in the seat the keys are shown above it. It hides with the HUD.
- **Destruction** (engine patches E54, E54b, E54c, E54d, E54e, E56): rounds chip real fragments off stone, concrete,
  brick and wood anywhere and dig dents into any wall that grow with every hit (an assault rifle's after two or three
  rounds at a spot, an SVD's at once); a grenade or a rocket knocks a crater out of the wall it goes off at, on any
  level; rounds into a thin wall add up until a hole opens through it, and bullets fly through the hole. The
  construction site on Wild Territory is a destructible building: bullets knock its pieces out, an RPG blows them out,
  and whatever loses its supports breaks off and falls - slabs, columns, whole floors - breaking up as it lands;
  columns left bare topple over; what falls on people kills them. One call blows the ground floor's supports and
  brings the whole site down (for a scene). What was destroyed stays in the saved game.
- **Breakable props** (engine patch E57): crates, chairs, stools, tables, cabinets, beds, computers, radios, pictures,
  bottles, cans, barrels and the other loose things lying about on every level break apart under rounds, blasts and hard
  landings into pieces of their own surface that fly, clatter, lie a while and sink away (a stash box's loot is
  handed to the game's own death callback, not yet seen in a take). Wood takes rounds, metal mostly blasts; a blast does not reach through a wall or a floor.
- **Falling trees** (engine patch E58): every tree whose trunk is in the level's collision - 316 on the Army
  Warehouses, 425 on Agroprom - takes rounds and blasts by its trunk's thickness: a thin pine goes down to 25 rounds of
  an AK-74 or an F1 at its root, a big willow only to heavy blasts. It turns over its root away from the shots, faster and
  faster, until its trunk or its crown meets the ground, a building or another tree (it may hang on a neighbour),
  bounces once and lies there; what it falls on is hit by its weight and speed - a flesh under a pine's branches dies.
  Fallen trees stay with the saved game.
- **Poles, fences and lamps** (engine patch E59): the level's wooden, concrete and metal poles, its plank, concrete and
  chain-link fences (cut into pieces about 4.6 m long), its lamps and its wires break under rounds and blasts. A pole
  snaps over its foot and its top turns over away from the shots, carrying its lamps and snapping its wires in sparks;
  a fence piece is thrown over; a lamp drops in a burst of glass. What falls hits whoever it reaches. Rounds open
  holes in plank fences that grow with every round; a broken piece takes its collision with it - no wall of air where
  it stood. Broken ones stay with the saved game.

Work in progress. The full log of decisions, engine facts and pitfalls is in [MODLOG.md](MODLOG.md).

## Requirements

- S.T.A.L.K.E.R.: Shadow of Chernobyl (GOG) running on OGSR Engine 3.518.
- OGSR Engine sources (tag 3.519), Visual Studio 2022 with C++, Python 3.11.
- **Portal 2 installed**: its textures, sounds and portal gun model are converted by the scripts from your own copy
  of the game. This repository contains no Portal 2 assets and no files from the S.T.A.L.K.E.R. archives.

The scripts still have the author's paths hardcoded (`E:\Games\...`, `E:\github\OGSR-Engine`, `E:\SteamLibrary\...`):
change them at the top of `tools/*.py` and in `tools/build_ogsr.cmd`.

## Building

1. Engine: the ready-to-build source is the `portal-mod` branch of
   [ilyakislenko/OGSR-Engine](https://github.com/ilyakislenko/OGSR-Engine/tree/portal-mod) (OGSR Engine plus the
   portal patches and two build fixes for MSVC 17.14). Build it with `tools\build_ogsr.cmd` (or Visual Studio, x64
   Release) and copy `bin_x64\xrEngine.exe` into the game folder as `bin_portal\xrEngine.exe` (the stock `bin_x64`
   stays untouched). The same changes as scripts for any OGSR checkout: `tools/engine_patches/patch_e1.py` …
   `patch_e20.py`, applied in order (`python -I tools/engine_patches/patch_eN.py`).
2. Portal 2 assets: `tools/p2_assets.py` (textures, sounds), `tools/p2_gun_ogf.py` (the gun model as OGF),
   `tools/make_icons.py` (inventory icons), `tools/niva_grip.py` (the drivable Niva's wheel grip, made from the game's
   own config that `tools/xrdb_unpack.py` extracts to `_vanilla/`), `tools/car_hud.py` (the vehicles' dashboard
   textures, drawn with Pillow). Output goes to `_gen/` (not in git).
   The drone: `tools/drone_ogf.py` (its model), `tools/drone_hud.py` (the mini screen's textures) and
   `tools/drone_fpv_hud.py` (the FPV display: built and rendered in After Effects 2027, then cut into DDS textures and
   `pm_fpv_atlas.script`; needs After Effects, ffmpeg and Pillow).
   The T-800 scenes: `tools/t800_voice.py` (Mole's thanks, cut from the game's own voice; needs ffmpeg).
   Destruction: `tools/destruct_build.py` (the construction site's pieces and the chips), `tools/props_build.py` (the
   breakable props' pieces, cut from the game's own models; numpy).
3. Install into the game: `python -I tools/deploy.py` (backs up, installs `mod/gamedata` + `_gen/gamedata`, adds
   marked hook lines to `bind_stalker.script`, `ui_main_menu.script` and `ui_mm_main.xml`). Remove with `--uninstall`.

Run `bin_portal\xrEngine.exe`.

## Controls

The first time a save is played with the mod, the boots and the portal gun are put into the inventory.


| Key | Action |
|---|---|
| F8 | give the portal gun again (dev mode) |
| F9 | give the long fall boots again (dev mode) |
| LMB / RMB | blue / orange portal |
| R | close the portals |
| B | drone: launch it from the backpack / send it to the point under the crosshair (it hovers there) |
| K | drone: set it down at the point under the crosshair |
| U | drone: call it back into the backpack, from wherever it is |
| O | drone: fly it by hand (see below); O again to return (it levels out and hovers) |

| Key | Drone flown by hand, the normal mode (O starts in it): as a camera drone |
|---|---|
| mouse | turns it and tilts its camera (on a gimbal: the picture stays level) |
| W / S / A / D | fly along the view: forward, back, sideways (it leans into it); no key - it brakes and holds |
| Space / Ctrl | up / down |
| Shift | faster (20 m/s instead of 11) |
| C | switch to acro (C again back; the last mode is kept for the next O) |

| Key | Drone flown by hand, acro (a mode-2 radio: the mouse is the right stick, W/S/A/D the left) |
|---|---|
| mouse forward / back | pitch: nose down / up, as a rate - let go and it holds its attitude (flips) |
| mouse left / right | roll (barrel rolls, upside down) |
| W / Shift+W | throttle up / full; no key: the thrust that hovers it level |
| S | throttle cut (for flips and dives) |
| A / D | yaw |
| Space (held) | angle mode: it levels out and holds its height |

The drone is handed out once per game (or use it from the inventory: "Use" launches it, dropping it leaves it lying
there transmitting; a lying drone is picked up with F). Into a wall or the ground faster than 13 m/s its motors stop
and it falls (B lifts it again). The keys, the rates, the thrust, the camera's uptilt and the mouse's axes (roll or
yaw, pitch inverted or not) are in `config/portal_mod/pm_drone.ltx`.

A full battery lasts about 6 minutes hovering, a minute and a quarter at full throttle; in the backpack it charges
fully in 3 minutes. When only the charge for the way home is left, it flies home by itself, as a real drone's return
home does (flown by hand too: O takes it over again, and then at 5 % it lands where it is). Flat, its motors stop;
under 10 % it does not take off. The link is full within 180 m of the player and gone at 480 m, nearly halved through
a wall or a hill; flown by hand with no link for 2 s it comes back by itself.

U brings the drone back from wherever it is: lying somewhere out of reach, flat, or left on a level you have gone on
from. What cannot fly back, because it is flat or stuck, comes back into the backpack all the same, with the charge
it has. Fallen under the level (through a hole or off its edge) it comes back into the backpack by itself.

| Key | Car |
|---|---|
| F11 | a Niva in front of you, its driver's door towards you (dev mode); again: the junk motorbike, and so on in turn |
| F | get in (looking at the car, within arm's reach) / get out (on the driver's side; off a bike on its left) |
| W / S | gas / brake and reverse |
| A / D | steer |
| Space | hand brake |
| F1 / F2 / F3 | camera: the driver's seat / behind the car / free (SoC binds no key to the last two: set them in Options) |

The engine starts as you sit down and stops as you get out. An empty car stays on its hand brake. The bike's steering
is cut with speed (full lock at walking pace, a few degrees at 50 km/h), like a real one's. No level change while you
sit in any vehicle: get out at the level's edge.

| Key | Helicopter: the realistic flight (any live Mi-24; the default) |
|---|---|
| F | get in (looking at its hull, within arm's reach: «Сесть в вертолёт») / get out beside the cockpit |
| mouse | the cyclic: forward / back tilts the nose down / up, left / right banks it; the tilt holds where you leave it |
| W / S | the cyclic too: nose down / up |
| A / D | the pedals: the nose left / right (weaker with speed; at speed a bank turns it) |
| Space / Ctrl | the collective up / down; it stays where you leave it (Shift: faster); about 59 % hovers |
| R (held) | hover hold: it levels out against the drift and holds its height; with Space / Ctrl it climbs / sinks at 3 m/s, slower near the ground |
| V | the simple flight (below) and back |
| LMB | the nose machine gun (1470 rounds) along the hull: the pipper on the display |
| RMB | S-5 rockets (128), left and right in turn |
| F1 | camera: the cockpit (it rolls and pitches with the hull) / behind, in turn |

| Key | Helicopter: the simple flight (V) |
|---|---|
| W / S | forward / back |
| A / D | sideways (it banks) |
| Space / Ctrl | up / down (it eases onto the ground) |
| Shift | faster forward |
| mouse | the view; the nose follows it; the guns fire at the point you look at |

The call radio («Рация вызова Ми-24») is handed out once per game: used from the inventory it calls a Mi-24 - it
flies in and lands on a free pad near you (the one called before comes back while it is whole). The pilot's display
(drawn in After Effects) shows the speed, the height over the ground, the vertical speed, the heading, the bank and the
pitch, the collective, rounds and rockets, the hull, the pipper, the flight path marker, the horizon with the pitch
ladder and warnings (ЗЕМЛЯ, УДАР, ПОЖАР, КРЕН, ПЕРЕЗАРЯДКА); the key hints show for a while after you get in.

The hull into something faster than 7 m/s or a landing faster than 4 m/s down costs hull; the rotor meeting a wall or a
tree faster than 4 m/s destroys it and throws you out beside the cockpit (a slower touch costs 12 %). Under 30 % it
burns. Bullets and blasts meant for you hit the helicopter. Out in the air, with nobody at the controls it comes down
by itself (hard); out on the ground the engine stops and it stays put (across saves too). On the ground with the collective down it rearms in 30 s. At the controls there is no saving and no
level change. The ammunition, the rearm time and the call are in `config/portal_mod/pm_heli.ltx`.

### Replay (for filming; engine E53, E53b, E53c)

Play a take once, choose the camera afterwards. The game keeps the last 60 s of the world in memory all the time
(every object's position and bones, particles, sounds, lights, every bullet's path, portals, the time of day, the
weather and the wind);
End opens it as a replay with the world stopped and a free camera. Nothing is replayed from input: what was drawn is
posed back from the record, so the replay matches the take frame for frame.

| Key (in the game) | Action |
|---|---|
| Insert | start recording a take / stop and save it (`replays\take_<date>_<time>.pmr`; kept whole, up to 10 min) |
| Home | save the last 60 s (the ring) as a take |
| End | open the last take (just recorded), else the ring, as a replay |

| Key (in a replay) | Action |
|---|---|
| mouse | look round |
| W / A / S / D, E / Q | fly forward, back, sideways; up / down (Shift x4, Ctrl x1/4) |
| wheel / Shift+wheel | FOV (zoom) / the flight's speed |
| Z / C | roll; X resets the roll and the FOV |
| Space | pause / play (at the end: from the start) |
| Left / Right | held: back / forward x2 (Shift x8); paused: one frame |
| Up / Down | playback speed x2 / :2 (1/256 .. 4) |
| Home | back to the start |
| K | a camera key here and now (position, direction, FOV, roll, the replay's time) |
| Delete / Shift+Delete | remove the last key / all keys |
| P | fly the camera through the keys (a spline; the replay's time follows the keys - two keys with the same time stop it while the camera moves) / stop |
| 1 .. 9 | the path slot (the keys are saved to `replays\<take>.cam<N>` as they change and loaded with the slot) |
| T | follow (look at) the object in the middle of the frame; T again (or moving the mouse): free |
| V | through the eyes of the character in the middle of the frame, while he is alive (his own body and weapon are hidden); V again (or the mouse): free |
| B | the bullet camera: rides with the bullet in flight nearest the middle of the frame, else the next one fired, from the muzzle to the hit - beside the muzzle as it leaves, then just behind it, slowly swinging round it; the replay slows down by itself (about x1/1000 at the muzzle and the hit, x1/60 between); a metre short of the hit the camera stops and watches it go in, looks at the hit a while and lets go (paused). Wheel: its FOV; B again: off |
| H | the hint: the status line, the keys, nothing (a clean frame) |
| End | close the replay (back where the game was) |

The game's HUD, the crosshair and the hands are off in a replay. The ring's length, the recording radius and rate are
in `config/portal_mod/pm_replay.ltx` (`ring_seconds = 0` keeps only Insert recordings). Scripts drive it through
`level.replay_*` (open, seek, speed, pause, cam, look_at, eye, key_add, path_play, path_save / load, bullet_cam,
bullet_cam_at, info...; see the `replay` lab scenario). Particles (smoke, fire, sparks) are simulated again from the record with the live take's own
steps and random sequences, so they repeat the take to the puff; in slow motion they move on smoothly between their
steps. At the `bullets` speed (`pm_replay.ltx`, 1/4) and slower every bullet is drawn in flight - a hot slug with a
glow and a fading trail, from the muzzle to where it hit, arriving as the hit's blood or dust appears (through
portals, off ricochets, through a body; a tracer round glows in its tracer colour); faster, the tracers as the game
draws them. Near the camera a bullet is its ammo's own model, spinning with the barrel's twist: every round in the
game has one, made from the real bullet's size and look by `tools/bullet_ogf.py` (5.45 7N6 and AP, 5.56 SS109 with
its green tip, 5.7, 7.62x54R and B-32 with the black tip and red ring, the minigun's 7.62x51 tracer, the Mi-24's
12.7 B-32, 9x39, 9x18 with the PMM's cone and the PBP's steel core, 9x19, .45 and its hollow point, 00 buckshot, the
ribbed slug on its felt wad, the flechette; armour-piercing rounds have a black tip); which ammo fires which bullet,
and the twist, is `[pm_replay_bullets]` in `pm_replay.ltx` (`tools/bullet_preview.py` draws them all without the
game). The first-person muzzle flash is shown at the weapon's
world model; the rain falls, the grass sways and water and fire shaders move as in the take, slowing down and stopping
with the replay. Not recorded: the player camera's own post effects (hit, explosion flash). Scripts keep running while
a replay is open, and keys a script sends go to the replay.

### Destruction (engine E54, E54b, E54c, E54d, E54e, E56)

**Chips.** Every round into stone, concrete, brick or wood throws real fragments off the spot - flakes, chunks and
splinters in the material's own texture that fly, bounce, roll, come to rest and after a while sink into the ground -
with dust. A pistol knocks off a crumb or two; an assault rifle's 5.45, 5.56 or 9x39 and buckshot a fragment and a puff
of dust; the 7.62x54 (SVD, PKM), the minigun's 7.62x51 and the 12-gauge slug big chunks; the 12.7 heavy machine gun and
the Gauss rifle the most. How much each round does is `[pm_destruct_ammo]` in `config/portal_mod/pm_destruct.ltx`.
(Before E56 only one fragment of each of the 48 shapes was drawn at a time - the engine draws a model once a pass and
the fragments share them; now every one is.)

**Dents in any wall (E56)**, on every level, whatever its thickness. Rounds into a face of stone, concrete, brick,
asphalt, tile or wood add up at a spot (within 10 cm); past 5 damage there is a dent: the face is cut away inside a
ragged edge and a bowl of broken stone in the material's own texture shows behind it, lighter at the top and darker
deeper, with a thin dark lip and fresh dust round the edge. Every round after makes it wider and deeper (5 cm in radius
at 5 damage, growing as the square root of the damage up to 32 cm; brick 15% and wood 30% wider). On the bar's level
(`destruct:here`, the long concrete wall 100 m from the bar): an AK-74 opens one from the second or third round at a
spot, 9-11 cm in radius by the eighth; one SVD round makes 8 cm at once, three 12-15 cm. A grenade, an RPG rocket or a VOG dents
every face round it - an F1 0.7 m from the wall leaves a crater 0.45 m in radius with soot round it and throws chunks out
of it - anywhere, not only at the construction site. At 8 m they show plainly at an ordinary field of view. On a thin
wall the dent is where its hole opens later (the hole takes the dent away). The 48 nearest dents within 70 m are drawn
(`dent_draw`, `dent_draw_dist`), 400 kept per level (`max_dents`); the bowls cast no shadows. 38 dents in sight cost
about 1 ms a frame (7.6 -> 8.4-8.8 ms at the bar's wall); without the grouping below it was 4.5 ms.

**Holes in thin walls**, anywhere on a level. A wall up to 45 cm thick (concrete fences, brick sheds, plank walls;
the thickness is measured to its far face) takes rounds into a spot until their damage passes what its thickness and
material can take - then a hole opens through it, wider with every round after (up to a third of a metre), its edge
broken and dark, fragments bursting out of the far side. Bullets fly through a hole. At close range a 15 cm concrete
fence opens to one 12.7 round or three 7.62x54, a 12 cm brick wall to half that; a 7 cm concrete wall opens to the first
Gauss round and is a third of a metre wide by the sixth. Thicker walls only chip. Since E59 an assault rifle's round
counts too (`hole_min_damage` 3, was 9): sustained fire into one spot opens a 12 cm brick wall in about seven rounds of
an AK-74; planks (a plank fence's piece, a wall under 6 cm) open to the first round, 4 cm in radius, and widen with each one.

**The construction site on Wild Territory** comes down. `tools/destruct_build.py` cut the building out of the level's
own files into 903 pieces of concrete and brick (Voronoi cells with rough borders: 2 m in concrete, 0.8 m in brick),
each with its share of the original textures and broken faces inside, held by 2224 bonds to each other and to the
ground. Everything on it comes down with it: the concrete stairs between the floors are pieces, the wooden ladder,
the boxes and doors on its walls go with the piece they are on, and the scaffold planks and iron sheets that touch
no piece are pieces of their own; no invisible wall is left where it stood (the level's collision is cut along the
building's surfaces too - of the 1040 m2 that stayed before, 0.4 m2 of slivers are left above head height). Bullets wear pieces down and knock them out (with the holes above), an RPG rocket or a grenade blows out what
is near it. Every piece knows its load path to the ground: what loses it - or carries more than its bonds can hold,
bending included - breaks off and falls as one rigid body with whatever is still bonded to it, splits up when it lands
hard, and smashes the pieces it lands on: take the ground floor's supports out from all sides and the floors above
come down. What a blast leaves goes in a part, not as a whole: an overloaded bond breaks only within 2.5 m across of
a piece destroyed (`cascade_radius`) - the loads go to the ground down the shortest paths only, where a real frame
shares them round, and one rocket at a corner of the ground floor took the whole building down bond by bond, with
overloads of x100-x1000 far from it; a piece left hanging under another (what it stood on gone) falls
(`strength_hanging`). A bare column does not stay up on its stub either: every piece leans a little (a real building's
imperfections, `sway`) and a blast pushes what is near it sideways; what its neighbours do not brace passes that moment
down its stack, and the stack tips over its contact below once the moment passes what the weight above and the
concrete's tensile strength hold - it goes over its edge, turning, while a squat block only rocks. Until the first
piece goes the building is the level's own lightmapped one; after that its pieces take the sky's light evenly
(`light_sky`, matched to the lightmaps) and cast the sun's shadows on each other. In the lab RPG rockets go round the
ground floor a quarter of the building at a time, then at the foot of whatever still stands tallest. The first
rocket at the ground floor takes out what is round it and what stood on that - 140 of the 903 pieces (755 before the
cascade limit); eight rockets bring down 809, and of the 712 that stood above head height 64 are left (the crane's legs
and a few stubs) over one field of rubble. 88 fps while it falls (11.4 ms a frame; one frame over 50 ms, 84 ms, the
camera's move to another spot): past 100 bodies moving at once the parts let go together are glued into bodies of up
to 40 pieces that split back into their parts on their first landing (`max_released_bodies`, `glue_max_pieces`; the
whole building coming down at once let 240 parts go in one frame - 100-146 ms frames for two seconds without it), and
past 60 a small part breaking off on landing crumbles to rubble (`max_moving_bodies`, `crumble_pieces`,
`crumble_volume`).

**What falls on people kills them.** A falling body that reaches a living creature hits it by its mass and speed
there (`crush_*` in `pm_destruct.ltx`): a plank grazes, a tonne of slab off the first floor kills through any outfit,
and a body of 800 kg or more kills whoever it comes down on even when his own capsule slows it. The player too
(`crush_actor`), and the kill is the player's (`crush_blame_actor`). Never hit: `crush_immune` (sections) and any
object a script marks - `level.destruct_crush_immune(npc:id(), true)` - for Kruglov in the scene below.

**Demolition, for a scene.** `level.destruct_demolish(pos, radius, y_lo, y_hi)` sets off charges in every standing
piece that reaches into the band y_lo..y_hi metres over the ground under the building (within `radius` of `pos`
across; 0 - the whole building): eight bangs spread over them, the pieces in the band turn to rubble, nothing over
them stays anchored, most bonds between the pieces over them break, and what stood on them comes down in parts; it
returns how many pieces it blew. The charges hurt no one; what comes down does. In the lab (`destruct:scene`) five
bandits standing in for the mercenaries on the ground floor under the first floor and one more standing in for
Kruglov among them (immune), then `level.destruct_demolish(site, 0, 0.3, 2.6)`: 188 pieces blown, 900 of 903 down
within seconds (183 parts let go, glued into 100 bodies), the five crushed, "Kruglov" alive; the back of the building
lands on the bank it leans on. Frames while it comes down: 11.0 ms mean, the worst 45 ms, none over 50.

**Frame time (E54e).** `level.destruct_profile(true)` writes a `PROFILE` line each second (the game's update, the
render, the second thread's physics, the wait for it, the engine's stat timers, draw calls by pass, bodies moving) and
one for every frame over 40 ms. What it found and what changed: a floor coming down whole was one body of 1500-2000
boxes against the level and its neighbours - 10-30 ms of collision a frame; such a body now collides as its boxes
merged on a grid (2090 boxes into 183: `body_merge_boxes`). The pieces' sun shadows were 5800 draw calls in the three
cascades; a piece under 0.6 m (and the chips) casts none in the second cascade, under 1.2 m none in the third
(`shadow_min_radius`) - 3800 with twice as many pieces in sight. The demolition's worst frame went from 56 to 39 ms;
the field of rubble after it runs at 9.4 ms a frame (about 105 fps on an RTX 3060 laptop at 1920x1080). E56: with every
fragment drawn the 600 of the demolition cost 3 ms more; a fragment under 10 cm casts no shadow and one farther than
45 m is not drawn (`chip_shadow_min`, `chip_draw_dist`): the field of rubble now 11-12 ms with all of them in sight,
the demolition 14.0 ms a frame on average (its worst frames, 50-75 ms, are the moment 100 bodies land - the physics).
The dents go to the shaders in groups of eight close ones with a sphere round each group: a pixel outside a group's
sphere skips its dents, and the grass, particles, far LODs and the HUD never test them.

**Saved with the game.** What was destroyed on each level - pieces gone and worn down, the fallen pieces where they
lie, holes in walls, dents (E56) - is written beside the save as `<save>.sav.destruct` and kept across level changes: loading a save
puts the building back as it was then (on the same level it is first made whole again), a new game starts with all of
it standing.

Not yet: light does not come through holes (their shadows stay), NPCs do not see through them and nobody fits through
one. A dent does not change the level's collision (a bullet or a grenade stops at the wall's face, not in the dent), its
bowl is lit as a small object (darker than the lightmapped wall in deep shade) and the level's baked shadows stay on
the wall round it; trees, grass and dynamic objects take no dents. Only the construction site on Wild Territory falls
apart; every other building only takes dents, chips and holes. The pieces' broken edges are stepped (a 10 cm grid), the inside of the building is as light as the outside once it
is pieces, and a window's thin brick infill is gone with the cut. The strength, the toppling, the explosions, the holes
and the light are tuned in `pm_destruct.ltx`.

### Breakable props (engine E57)

Every loose physics object whose model `tools/props_build.py` cut - 155 of the game's models in `meshes\physics\`
(crates, barrels, gas bottles, canisters, bottles, glasses, plates, pans, pictures, posters, fans, radios, computers,
keyboards, tables, chairs, stools, beds, cabinets, junk) and `meshes\objects\dynamics\` - breaks. Each model is cut
into 3-14 pieces (Voronoi cells across its own surface in its own textures, made slabs as thick as a plank, a sheet or a
pane, with walls along the cut); props.bin holds each piece's box and mass. A prop takes damage until it has had its
hit points (`[pm_props]` in `config/portal_mod/pm_destruct.ltx`: its material's a metre times its size - wood 65, a
chair 82, a 1.5 m crate 95, a table 131; metal 250, a safe 447; glass 12): an AK-74 round does 35 to wood, plastic or
glass and 3.5 to metal (`fire_*`) - three rounds break a chair or a crate -, a blow 60 x its power, a blast 100 x its hit
x (1 - d / radius)^1.5 - an F1 breaks a chair or a crate within 3 m, an instrument within 4 m, pictures and monitors within
5-6 m, not a safe. A blast reaches only what it sees: rays from it to the prop's middle, top and foot, the share of
them the level does not stop (`blast_cover`; it went through floor slabs before). A prop a hit has thrown breaks if it lands hard (`imp_dv_*`). Then its scripts get its death (a stash
box spills its loot), it goes for good, and its pieces fly as bodies of their own from its place with its speed and
spin, pushed away from the hit (the harder the hit the faster), clatter as they land, lie for 4 minutes and sink into
the ground (260 at most at once: the oldest sink first). Wood and stone throw splinters where rounds hit (the
destruction's chips), every break has its dust and its material's sound. Not taken: doors, lamps, fences, anomalies,
bodies (other tracks), objects that have a story id or logic of their own (a loot box with `[drop_box]` is taken), and
the game's own breakable boxes (`physic_destroyable_object` with a `[destroyed]` model - they keep breaking their own
way). Rounds go through a prop into what is behind it, as in the game. Its cost: the props' update takes 0.1 ms a frame;
at the Freedom base on the Army Warehouses the frame was 9.8-10.0 ms before an F1 and 9.6-10.3 ms with its 26 pieces
lying in sight. `level.props_info()`, `level.props_near(pos, radius)`, `level.props_break(id)`,
`level.props_debug(true)` (or `debug = true` in `[pm_props]`: a log line for each hit and blast; every break is logged
anyway). My Mods' destruction switch stops it.

Not yet: the pieces do not break again and hurt no one; a broken prop is not saved (a loaded save has it whole again,
its pieces gone); the game's own breakable boxes break as before, into their own parts; a stash box spilling its loot
when it breaks is the game's own death callback, not yet seen in a take. The F1 distances above come from the formula: in the
lab takes every rifle target broke (6 of 6 twice), an F1 has not yet gone off by a prop since the rays went in.

### Falling trees (engine E58)

A tree is an MU instance of the level (an FLOD and its parts with `flora\` shaders, drawn instanced by its own matrix);
its trunk is found in `level.cform` (`materials\tree_trunk`): the plane 0.9 m over its root cuts those triangles, the
cut chain round the root gives the trunk's axis and its radius (a pine's trunk is one tall cone of 14 triangles, a big
willow's a hull of hundreds; the radii match the trunks' own meshes to 10 %). Its collision is that piece and the loose
ones (branches, the crown's bush hull) nearest its trunk in its box. Trees with no trunk in the collision - bushes,
saplings, 226 small ones on the Army Warehouses - are left alone (rounds pass through them anyway). Hit points
(`[pm_trees]` in `config/portal_mod/pm_destruct.ltx`): 5300 x r2 (r 0.12 m 76, r 0.27 m 385, past r 0.48 m 1200); an
AK-74 round on the trunk below 2.5 m does 3 (the destruction's `pm_destruct` of the ammo; higher up, in the branches,
15 %), a blast 110 x its hit x (1 - d / radius)^1.5 x the share of two rays from it that reach the trunk (through crowns,
not through walls) - an F1 0.8 m from a pine's root did 192. At 70 % it creaks, at its hit points it cracks and comes
down: its collision triangles leave the static model, the renderer draws it by a new matrix each frame, and it turns over
its root like a rod (w' = 1.5 g / L sin th) away from the shots or the blast; four points along the trunk and two in the
crown sweep their arcs by rays - the crown's lower branches keep it off a slope - and the first hit stops it (a pine of
9 m lands in 2.9 s, one of 16.5 m in 3.6 s at 19 m/s at its top). Whatever stands under the trunk or the crown when it
passes faster than 2 m/s is struck (`crush_*`: half its mass up to 3 t, 0.5 m v2, half that under the branches; past
6000 J it kills whatever the outfit); physics objects are pushed. Crash and thud sounds, leaves and splinters where it
lands; a fallen trunk is a static box. Fallen trees stay across level changes and with the saved game
(`<save>.sav.trees`). Its cost: building the trees takes 0.15-0.2 s once a level is loaded; the frame was 10.4-11.1 ms
before any tree fell, 9.3-10.7 ms while they fell and 9.6-9.9 ms with three lying (the Army Warehouses, trees06).
`level.trees_info()`, `level.trees_near(pos, radius)`, `level.trees_fell(id, dir)`, `level.trees_debug(true)` (or
`debug = true`: a log line for each hit). My Mods' destruction switch stops it.

Not yet: a fallen tree does not break apart or roll, and a tree hung on a neighbour stays leaning; trees with no trunk
in the collision stand.

### Poles, fences and lamps (engine E59)

`tools/statics_build.py` (numpy, run with plain `python`) finds them in each level's own files by their textures
(wooden poles, concrete masts and lampposts, plank, concrete and chain-link fences, street and yard lamps, floodlights,
wires) and writes `levels\<level>\level.pms` and their models into `_gen` (from the user's install, not kept in git):
a pole is its upright shaft with what rides on it (crossarms, insulators, a lamppost's arm and head, touching within
3 cm in a box 2 m round and 2.5 m over it) and its footing, cut at its foot into a top and a stump with caps; a fence
run is cut into pieces about 4.6 m long; a lamp is its glass with its housing; a wire is linked to the poles whose tops
it touches (counts, e.g.: the Bar 16 poles, 468 fence pieces, 114 lamps; Agroprom 35 / 240 / 79; Yantar 22 / 117 / 22
and 48 wires). Each one's own triangles of the level's collision are found there too: a collision triangle that lies
mostly on its render surface is its own, and one that lies on several pieces at once (a fence's long quad over three
of its pieces) or runs on past one into the level is cut by where its points lie into a piece for each - at load the
triangle leaves the level's collision and its pieces come in (the Bar: 8040 cut into 24204), so a broken piece takes
exactly what was under it and nothing of its neighbours'.

Hit points by kind (`[pm_statics]` in `config/portal_mod/pm_destruct.ltx`): a pole by its cross-section, a fence piece
by its face; an AK-74 round does 3 to wood, a third of that to a metal pole, a tenth to a concrete mast and a
twentieth to a concrete slab (blasts bring those down); rounds pass a chain-link mesh (its material is shot through)
and an F1 breaks it. A wooden fence piece goes to 4-10 rounds, a Bar lamppost to about 75, a lamp to one. A blast does
110 x its hit x (1 - d / radius)^1.5 where a ray from it reaches the object. Past its hit points the object's triangles
leave the level's index buffers (written degenerate, a range at a time, at the next frame's render) and its collision,
and it goes on as a rigid body of its own boxes: a pole's top turns over its stump (which stays, with a static box)
away from the shots or the blast and is helped over until it leans 35 deg (a heavy mast would sit balanced on its
shattered foot); the lamps on it ride with it and its wires snap in sparks; a fence piece is thrown over; a lamp drops.
A falling body strikes the creatures it reaches by its weight and speed (a concrete pole with its crossarm killed a
flesh at 11.8 m/s, 15 kJ). Plank fences take holes from every round (the destruction's thin-wall holes with the fence's
own thickness: one AK-74 round opens one 4 cm in radius, each one after widens it), with no dents; a broken piece's holes and dents go
with it. Kept across level changes and with the saved game (`<save>.sav.statics`). `level.statics_info()`,
`level.statics_near(pos, radius, kinds)`, `level.statics_break(id, dir)`, `level.statics_probe(id)` (the level's
collision met inside its box), `level.statics_debug(true)`. My Mods' destruction switch stops it.

Not yet: broken pieces do not break again; the fallen models look darker than the lightmapped level around them;
glass and small things, and the buildings of every level, are the next tracks.

## My Mods

The main menu has a **My Mods** button (between Save and Options). It opens a window with a switch for each mod. Apply
saves the switches to `mod_manager.ltx` in the game's app data folder, never into a save. A switched-off mod only stops
acting: its keys do nothing, its scripts are not updated, its hooks do not fire. Its items and config sections stay in
the game, so every save loads with any combination of switches.

| Switch | Switched off |
|---|---|
| Portal Gun | the portals close and the gun does nothing |
| Long Fall Boots | the boots are an ordinary artefact |
| Recon Drone | B / K / U / O do nothing; a drone out of the backpack is back in it at once (its display and FPV view shut); "Use" on the drone item launches nothing and the item comes back |
| Niva and Junk Bike | nobody gets in (no hint, F does nothing); a driver is put out on the driver's side and the dashboard shuts; F11 (dev) brings none; the cars stay where they are, held on the hand brake |
| Mi-24 | nobody gets in; a pilot is put out, in the air onto the ground 12 m beside the hull (with nobody at the controls it comes down by itself), and the display shuts; the radio calls nothing and comes back; a Mi-24 on its way stays where it is |
| Replay | Insert / Home / End do nothing; the ring stops and is let go (a recording under way is saved as a take first, an open replay closes) |
| Destruction | no chips, holes or broken pieces from bullets or blasts, nothing more gives way; pieces already falling land as they are, crushing no one; what was destroyed stays as it lies, in saves too |
| T-800 | no armour, door kicks, gun in each hand or weight limit; the M134's barrels rest |
| AI Bot | (shown when its script `bot_core` is in the game) the bot is not updated |

The engine's side of a feature (the Mi-24, the cars, the replay, the destruction) is switched in the engine too (E55):
the engine reads the same file when a level is made, and the script sets it at each level's start and on Apply
(`level.pm_feature_set`). A game saved at a car's wheel (saving at a helicopter's controls is barred) loads with the
player put out of the car when the cars are switched off.

## Tests

`tools/lab.py` runs the game on a separate lab profile with an autotest scenario and records a video
(`python -I tools/deploy.py --autotest bar`, then `python -I tools/lab.py --engine bin_portal --save bar --record take`).
Scenarios: `boots`, `portals`, `gun`, `bar` (shooting through portals), `npc` (NPCs and corpses through a floor
portal), `walk` (walking into portals, standing in one, floor and wall portals), `mods` (save `t800_rosd`: the My Mods
window's nine rows; the gun, the boots, the drone, the cars, the Mi-24, the replay and the destruction switched off -
each checked dead - saved and loaded off, then each back on and working; the drone, the Niva and the Mi-24 switched off
with the player in them, a game saved at the Niva's wheel loaded with the cars off), `drone` (launch, two points, setting down, flying it by hand, the recall), `drone:acro` (flown by hand: a front flip,
a barrel roll, upside down, a yaw turn, a power loop, angle mode), `drone:power` (the battery's and the link's limits:
low and critical charge, no take-off, flat in the air, the lost link's failsafe and return, charging), `drone:mouse`
(the normal mode: up, a mouse turn, the camera's tilt, forward along the view and braking, sideways, down, C to acro
and back), `drone:rescue` (never lost: online 230 m off, the low battery's return home, U on a flat drone, flat on
the way home, fallen under the level, one left lying after a save load, one offline 400 m off), `car`
(walk up, get in, drive, full-lock turns at 13 m/s, the hand brake, get out; the dashboard's speed against the real
one, its revs, gears and hand brake lamp), `car:bike` (the same on the junk motorbike: the lean in both turns, upright
when stopped, on its stand after), `replay` (engine E53: a short fight - an AK burst at three bandits, an explosive
barrel - recorded, then played back from seven cameras: the take's own, a slow-motion orbit round the explosion, a
bandit's eyes, far away on a long lens following the player, a flight through camera keys saved to a slot and loaded
back, a pause and scrubbing back, the bullet camera on the first bullet that hit a bandit). `destruct` (engine
E54-E54e, save `dikaya` on Wild Territory: a hole shot through a thin wall near the construction site, the Gauss rifle
at the building's wall, then RPG rockets at its ground floor round it a side at a time and at the foot of the tallest
stack still standing until no more than a tenth of what stood above head height stands (26 rockets at most), the
collapse watched to rest - frame times logged, the slow ones named; then the game saved, one more blast, the save
loaded: the building must be as saved and nothing more fall; `destruct:holes`, `destruct:chips`, `destruct:rpg` for
one part), `destruct:scene` (engine E54e: five bandits on the construction site's ground floor and one immune among
them, the supports blown with `level.destruct_demolish` - the five must die under what comes down, the immune one
live, the building's mean height drop to 60% or less), `destruct:rocket` (engine E54e: one RPG rocket where the
first of `destruct` goes, the side the closing shot looks at filmed before it - no more than 40% of the pieces may come
down; `solve_debug = true` in `pm_destruct.ltx` logs each pass of the solver: which way the bonds broke, what went),
`destruct:here` (engine E56, any level from where its save stands - on the bar's level 100 m off at the long concrete
wall: the AK-74 eight rounds at one spot (a dent within five), the SVD three at another (a dent from the first), an F1
before the wall (a crater of 0.15 m or more), filmed as the player sees them and close; then the SVD over a 9 x 4 grid
of the wall and the frame profiled at the same view before and after), `destruct:props` (engine E57, save `military`
- the Freedom base on the Army Warehouses: the frame profiled with nothing broken; up to six wooden, plastic or glass
props of different models over 0.5 m shot with an AK-74 as the player sees it, twelve rounds each, each round only once
the camera's own ray (from `device().cam_pos`) meets the prop at the crosshair and 6 cm round it - another spot when it
does not; an F1 on the floor among the most props in plain sight of each other, the frame profiled at that view before
it and with the pieces lying after; PASS when three props broke to rounds and pieces were made), `destruct:trees`
(engine E58, any level with trees, the save's spot - save `military`: the nearest thin tree within 250 m with a clear
line of fire from 10 m shot with the AK-74 as the player sees it until it comes down, then filmed from the side; an F1
at the root of another (r 0.07-0.18 m first) filmed from the side; a third brought down by `level.trees_fell` onto a
flesh held by script control 0.55 of its height out, the player beyond it; the frame profiled before, while they fall
and with them lying; PASS when the first two lie and the third struck the flesh), `destruct:statics` (engine E59, any level with a
`level.pms`, the save's spot - save `bar`: a wooden or metal pole within 300 m shot with the AK-74 as the player sees it
until it breaks, filmed from the side as it falls; a wooden fence piece over 1 m shot; an F1 at the foot of a concrete
slab, a wooden fence or a pole; a lamp shot; a pole broken by `level.statics_break` onto a flesh in its fall line; a
piece of each fence kind broken by script with `level.statics_probe` before and after - the level's collision across
its own box, none left; PASS when the pole lies, the F1 broke something, the flesh was struck and no piece left a wall
of air).
