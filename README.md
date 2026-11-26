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
- **NPC wounds by body part** (engine patch E71): a round in a leg makes a stalker limp - slower, on SoC's own
  wounded walk, which the game has always had and never used; a badly hurt leg puts him down: he staggers, drops his
  weapon, goes down to the ground and sits wounded, moaning for help. A round in an arm knocks his
  weapon out of his hand onto the ground; he then draws his pistol, goes to pick it up or runs. A heavily wounded one
  may give up: he drops his weapon and lies pleading with the game's own wounded lines until a medkit heals him or
  someone finishes him. Wounded ones call for help and their comrades near turn on the shooter. The damage is the
  game's own; only the reactions are new.
- **Radio reinforcements** (E73, scripts): a camp or post whose people see an attacker radios for help - the radio's
  click, the caller's voice (the military's the game's own radio commander: "Приём, база! Нас атакуют!"), his line on
  the HUD and the base's answer through his radio. A squad of that faction - the level's own respawn sections, so the
  location's men, outfits and guns - comes from out of sight and runs in to the fight; the military on Cordon and
  Agroprom send the Mi-24 with the second call, circling the fight with its gun and rockets. More dead bring more calls,
  then the camp is quiet for ten minutes and the squads go home.
- **The T-800's machine vision** (engine patch E76): J turns on the robot's own red vision, in the game and in a
  replay from any camera - the series' After Effects HUD drawn by the renderer itself: the red grade, scan lines,
  glow, grain, glitches on hits and locks; people and mutants glowing by body heat (only what is in sight - no
  wallhack; an invisible bloodsucker shows as a heat shape); brackets springing onto every creature in sight and
  following its bones, the priority target's card typed out with the game's own data (name, faction, rank, weapon,
  health, distance, threat), a lock on the one under the crosshair, a kill stamp, data streams at the edges. The
  threat is what can hurt the T-800 by its armour's rules (an RPG man far over a bandit with a PM), with the reason on
  the card. Shift+J steps through its modes: ТАКТИКА for play (thin brackets on enemies, a compact card), АНАЛИЗ (the
  whole HUD), СКВОЗЬ СТЕНЫ (the living through walls), ТЕПЛО; scenes put up their own cards, plates and log lines.
- **Breakable lights** (engine patch E75): a round through a lamp kills it on any level - the Bar's hanging and wall
  lamps, street lamps, the lights put into the level's own fixtures: a last flash, glass flying, sparks with an
  electric pop, and the room goes dark lamp by lamp; it stays broken in the saved game. A round into a stalker's lit
  head torch takes it out with sparks (he flinches and lives). Enemy rounds can break the player's own torch: it
  flickers, then dies; switched on again out of fire it is fixed in a few seconds of fiddling.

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
   The T-800's reboot (E74): `tools/reboot_hud.py` (the boot sequence's text atlas; Pillow, the system's Consolas
   Bold) and `tools/reboot_sfx.py` (its sounds, synthesized; numpy, ffmpeg).
   The machine vision (E76): `tools/vision_font.py` (its HUD's font atlas and grid; Pillow, the system's Consolas).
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

### Replay (for filming; engine E53, E53b, E53c, E53d)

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
| F | the take's own camera: the game's, exactly as it was drawn (the recoil, the bob, a landing, the zoom), with the player's hands and gun as he saw them; F again (or the mouse): free |
| G | the hands and the gun on this camera: show / hide (by default shown on the take's camera, hidden on every other) |
| H | the hint: the status line, the keys, nothing (a clean frame) |
| End | close the replay (back where the game was) |

The game's HUD and crosshair are off in a replay. The hands and the gun are the take's own (E53d): 41 times a second
the take keeps the camera as drawn and every model the HUD drew - the hands, the gun, the second gun in the other hand -
with the pose of each bone, where it was drawn and the item held, so the reload, the aiming, a switch of weapons and
two guns come back as they were, slow motion and frame by frame too; on the take's camera (F) the shot's flame and
smoke are at the HUD's muzzle again. Takes from before E53d have no hands (take format 4 keeps them as a channel after
the rest; formats 2 and 3 still open). The ring's length, the recording radius and rate are
in `config/portal_mod/pm_replay.ltx` (`ring_seconds = 0` keeps only Insert recordings). Scripts drive it through
`level.replay_*` (open, seek, speed, pause, cam, look_at, eye, key_add, path_play, path_save / load, bullet_cam,
bullet_cam_at, take_cam, hands, hands_default, hands_state, info...; see the `replay` lab scenario). Particles (smoke, fire, sparks) are simulated again from the record with the live take's own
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
world model (at the HUD's muzzle where the hands are shown); the rain falls, the grass sways and water and fire shaders move as in the take, slowing down and stopping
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

Not yet: broken pieces do not break again; the fallen models look darker than the lightmapped level around them.

### Craters in the ground, holes in sheet metal (engine E60)

A blast over earth, grass, dirt, sand or gravel digs a crater into the level's own collision: whoever stands there drops
into it, what lies there rolls in. At load a pool of collision triangles (`pool_tris`, 49 152) is appended to the
level's static model, all of them far under the level; a crater of radius r takes the ground's triangles in a square
round it out of the collision (the parts of them outside the square come back clipped), lays a grid over the square -
each point the ground's height there less depth x (1 - (rho / 1.05 r)^2) - hangs a skirt under its rim, and refits the
model's tree (`CDB::MODEL::refit`, E60 in xrCDB: the pool's nodes are fitted again, the level's own only ever grow, so a
fallen tree's triangles brought back by a load are still found; only the pool's nodes and their parents are walked).
The radius is 0.42 x sqrt(the blast's hit) x sqrt(1 - its height over the ground / 1.6 m): an F1 on the ground 0.6 m,
an RPG-7 0.94 m, between 0.25 and 1.8 m; the depth 0.4 x the radius, no deeper than 1.6 m with the craters dug there
before; a wall, a slab or a trunk round it keeps it short of itself. It is drawn as an E56 dent of fresh earth (its own
bowls, `grnd\grnd_dirt_dark`, with the same profile as the collision). Rounds into the ground dig a pit - an earth dent
that grows with them; from 16 cm its collision is dug too, again each time it is a quarter wider. Kept across level
changes and with the saved game (`<save>.sav.craters`): a save loaded on the level puts the ground back and digs the
save's craters again. `[pm_craters]` in `config/portal_mod/pm_destruct.ltx`; `level.craters_info()`,
`level.craters_depth_at(pos)`, `level.craters_make(pos, r)`, `level.craters_ground(pos)`.

Tin, steel plate and slate (a garage's wall, a shed, a roof) take a small hole of their own from every round where it
hits - 1-3 cm, a round within a few centimetres of one widens it (`hole_*_sheet`); plaster walls take dents and holes as
concrete.

Not yet: asphalt keeps E56's concrete dents without a crater; the AI's level graph does not know of craters (a stalker
walks over one as over the old ground); only the 32 holes nearest the camera are drawn.

### Glass (engine E61)

Every piece of a `glas\*` texture on a level (a window's pane, a shop window, a greenhouse's or a hall's skylight, a
lab's partition) is cut out by `tools/statics_build.py` as an object of its own with the level's glass collision under
it - a big one in cells about 1.6 m (the Bar 166 panes, Rostok 663, Pripyat 132, Garbage 112). Glass lets rounds through
whole (its shoot factor is 1, so the game sends no hit for it): the bullets' trace now hands each such crossing to the
statics (queued from the bullets' thread, taken at the next update). One round or a blast that reaches it shatters a
pane: its triangles leave the level (drawn and collision) and a burst of glass and its sound take their place - no
body. Kept with the game like the poles. (Most of the zone's windows are painted on the walls' textures, with nothing
behind them: those stay.)

### Breaches (engine E62)

A blast within 1.2 m of a flat wall of stone, concrete, brick or wood no thicker than 0.5 m opens it: a hole through it
(drawn as the destruction's other holes; bullets fly through) on its faces 0.5 x sqrt(the blast's hit) x sqrt(1 - its
distance / 1.2 m), x 0.8 for concrete, 1.3 for wood, less the thicker the wall (an RPG-7 at a 25 cm brick wall 0.84 m,
an F1 half a metre off a 12 cm one 0.54 m), up to 1 m; kept off the floor and the ceiling on the blast's side and short
of the wall's ends. Its collision is cut in a square inside it (`portal_mod_craters::breach`: the wall's faces in the
square leave the collision, their parts outside come back from the craters' pool, the tree refitted), so whoever fits
walks through. Another blast there widens it (the radii add as squares). A building's own pieces, poles, fences and
panes are left to their own destruction. Kept with the game (the hole with the destruction's holes, the cut with the
craters). `[pm_destruct]` `breach_*`. A wall's thickness is measured by a ray back from beyond it: the game's ray picks
see only the front of a face, so a ray on from inside a closed wall never met its far side - until E62 only walls drawn
with both sides of their faces took a breach or E54b's holes; now any closed wall up to 0.45 m takes the rounds' holes
too. A round leaves no hole in a pole, a lamp, a concrete post or a tree trunk (they break or fall by
their damage, E62b); only a plank fence's pieces and the level's own walls take holes.

### NPC wounds (engine E71)

The engine (`xrGame/portal_mod_wounds.cpp`) puts every round that hits a stalker down to the part it hit, by the bone's
name - head, torso, left or right arm (the shoulder to the fingers), left or right leg (the thigh to the toes) - as the
health it took, and sends what follows as events to `scripts\pm_wounds.script`, which does the rest with the game's own
means. Thresholds in `config/portal_mod/pm_wounds.ltx` (health taken, 1.0 = a whole life). The damage is the game's
own: an AK round (0.35) into a bandit in a jacket loses its 0.15 to the jacket and is scaled by the bone - about 0.2 in a
leg, 0.1 in the chest, 0.04 in the forearm, 0.02 in the hand; a hit weaker than the jacket is cut to a tenth. So one round
in a leg lames him and a second puts him down:

- **Limp**: one leg has taken 0.05. Standing, he walks, runs and stands on SoC's `dmg_norm_` animation set (a full
  limping locomotion in `stalker_animation.omf` the game loads and never plays; the few sets it lacks are taken from
  `norm_`), at 0.62 of his walking and 0.55 of his running speed. The first leg round plays the game's own critical-hit
  animation for that leg when the game allows one (standing, in combat, a weapon in hand). He calls for cover.
- **Down**: both legs 0.32 together, one round of 0.25, or 0.12 each. When the critical-hit animation is over he drops
  his weapon, goes down to the ground where he is (SoC's `idle_to_wounded_0`) and sits wounded (`wounded_idle_0`),
  calling for help (`help_heavy`, `help_see` when he sees the player). SoC's own wounded scheme (`xr_wounded`) carries
  him: he is out of the fight, enemies may come to finish him, and a medkit given in the game's own wounded dialog stands
  him up. (No crawl: SoC has none - its unused `walk_fwd_crawl_0` is a hunched creep at a walk's height, the pelvis at
  0.76-0.83 m against `wounded_idle_0`'s 0.27; the engine keeps it for scripts, `level.pm_wound_set(id, "crawl", 1)`.)
- **Arm**: one round of 0.015 to an arm or the hand (at most once in 15 s). His weapon leaves his hand a quarter of a
  second after (once the critical-hit animation is done) and falls as a physical item; the game's AI then draws what
  else he has (a pistol), goes to pick the weapon up, or runs with nothing.
- **Surrender**: under health 0.35 each hit has a 0.25 chance to make him give up (0.30 more when he is down, 0.25 more
  with nothing in his hands, 0.25 more under 0.15 health; never Monolith or zombies, never a stalker under script
  control). He drops his weapon and lies pleading (`wounded_heavy`, `_2` or `_3`, the `help_heavy` lines) until he is
  healed or killed.
- **Calls for help**: a limping or arm-hit stalker shouts for cover (`need_backup`); every alive comrade of his
  community or a friend within 40 m, not wounded himself, gets the shooter into his memory as one who hit him (he turns
  on him) and the nearest answers (`backup`); 10 s between one stalker's calls.

A medkit (a health jump of 0.25 or more) heals every wound. Wounds are not saved: a loaded save starts with none.

Bot API (scripts):

- `pm_wounds.state(npc_or_id)` - nil when he has no wounds, else `{ legs = 0 | 1 (limps) | 2 (down: sitting
  wounded), arms = 0 | 1 (an arm hit, his weapon dropped), surrendered = bool, crawling = bool (the engine's creep,
  set only through `pm_wound_set`), parts = { head,
  torso, arm_l, arm_r, leg_l, leg_r } (health each took), last = the part hit last, who = id of who hit him last (-1 none),
  phase = nil | "fall" | "sit" | "surr" }`;
- `pm_wounds.legs(o)`, `pm_wounds.arms(o)` (numbers as above), `pm_wounds.surrendered(o)` (bool);
- `pm_wounds.list()` - `{ [id] = state }` of every wounded stalker online;
- `pm_wounds.surrender(o)`, `pm_wounds.down(o, from_id)` - make him give up / go down now (true when it started);
  `pm_wounds.heal(o)` - every wound gone;
- the engine's side: `level.pm_wound_info(id)` (`"legs=1 arms=0 surr=0 crawl=0 head=0.000 torso=0.120 ... last=leg_l
  who=0 last_dmg=0.180 t=12.3"`, `""` with no wounds), `level.pm_wound_events()` (the hits and reactions since the last
  call, `"id kind part who dmg health;..."` - the script reads it each update), `level.pm_wound_set(id, key, v)` (`surrender`,
  `crawl`, `legs`, `arms`, `clear`), `level.pm_wound_alert(id, who_id)`, `level.pm_wounds_switch(on)`,
  `level.pm_wounds_on()`, `level.pm_wound_tune(key, v)` (the engine keys of `pm_wounds.ltx`; `debug` logs every wound).

My Mods' **NPC Wounds** switch stops it in the engine and the script (E55's way: the engine reads `npc_wounds` from
`mod_manager.ltx` when a level is made, the script sets it at a level's start and on Apply): no limp, fall, dropped
weapon or surrender; stalkers down or surrendered are let go.

### Two guns, two targets (engine E70)

With a gun in each hand (the T-800's dual wield: a pistol or an automatic rifle in hand and its twin in the backpack)
the right gun fires where the crosshair is and the left gun keeps a target of its own. By itself it takes the nearest
enemy in sight that is not under the crosshair (nor the right gun's) within 75 m and within the arc a left arm has: 65
deg out to the left, 22 in across the body, 40 up, 38 down from the view. The middle mouse button gives it the enemy
under the crosshair instead (marked; pressed again on him it lets go). Only in sight: a ray from the eyes to the
target's chest, head or pelvis through the level, never through a wall. The lock drops when the target dies, has been
out of sight 0.4 s, out of the arc 0.9 s or past 85 m, and the next is picked; one it picked by itself gives way when
the crosshair stays on him and another enemy is there.

The left arm with its gun turns at its target about a point between its hand and its shoulder, easing in at up to 480
deg/s (the HUD's own narrower field of view is allowed for: on the screen the barrel points at the man). Its rounds go
where that barrel points - on the target once it is there - through the weapon's own fire: its spread, the camera's
kick, the flash and the shell at the turned gun. The trigger fires both: pistols in turn (the right round at the
crosshair, the left one at the left target), a rifle held both barrels at once (a round at each, two from the
magazine; the doubled hit of "both" is off while a left target is held). The left gun does not fire by itself: on
video two muzzles going off together at two men read as one machine splitting its fire, the shots come when the scene
wants them, and the shared magazine is not spent on whatever walks into the arc. With pistols in turn a shot's flash, smoke and
shell come from the gun that fired it from the shot's first frame (E77; before, that frame took them from the gun
that fired the round before, and the flash jumped across).

The HUD: a red bracket round each gun's target with П (right) or Л (left) at its corner and the distance under it; the
left one closes in from wide as its gun swings over and blinks until the barrel is on (within 2 deg); a marked one says
МЕТКА.

Scripts and the bot: `pm_dual_aim.set_left_target(id)` (true when it took him: a living enemy in sight within the arc and
75 m), `pm_dual_aim.clear_left_target(hold_ms)` (lets go; it picks by itself again after `hold_ms`),
`pm_dual_aim.set_auto(on)` (whether it picks by itself; on by default), `pm_dual_aim.get_targets()` (the right gun's id,
the left gun's id; nil for none), `pm_dual_aim.left_target()`, `pm_dual_aim.right_target()`, `pm_dual_aim.is_active()`.
The engine's side: `level.dual_aim_set(id, point)` (point 0 the chest, 1 the head, 2 the pelvis), `level.dual_aim_clear()`,
`level.dual_aim_target()`, `level.dual_aim_point(id, point)`, `level.dual_aim_error()` (degrees between the left barrel
and its target, -1 none), `level.dual_aim_switch(on)`, `level.dual_aim_tune(yaw_out, yaw_in, up, down, deg_per_s, tau,
pivot)`, `level.dual_aim_info()`.

In the third person (a scene's camera, E36/E39's two-gun pose, engine E70b) the left arm, otherwise the right arm's
mirror image, is turned from the shoulder at the left target (within 75 deg of the mirrored aim, eased the same way),
its gun with it, and its rounds leave that gun's muzzle for the target once the arm is on it (within 6 deg).

My Mods' **Split Targeting** switch stops it in the engine and the script (E55's way: the engine reads `dual_aim` from
`mod_manager.ltx` when a level is made, the script sets it at a level's start and on Apply): no second target, the left
gun mirrors the right one and every round goes to the crosshair.

### Radio reinforcements (E73, scripts)

`scripts\pm_reinforce.script` watches every camp and post of the level near the player - a smart terrain's gulag:
the checkpoint on Cordon's road, the bandits' camp at the Garbage's depot, Duty's posts, the Army Warehouses' base -
and reads its people's own AI: whom each sees as his enemy (`best_enemy`, `see`), who of them died. Settings in
`config/portal_mod/pm_reinforce.ltx`.

- **The alert**: one of the camp's people sees an enemy (the player or a stalker; mutants only with `monsters = 1`)
  within `see_dist` (100 m).
- **The call**: `radio_delay` (2.5 s) later the one of them who sees the attacker and stands nearest the camp's
  centre, not wounded, radios: the radio's click and his voice from where he stands - the military use the game's own
  radio commander (`script_replics\radio\commander`: "Приём, база! Нас атакуют!", "База! У нас перестрелка! Пришлите
  поддержку!"), the others their own voice set's calls for help (`help\not_wounded`: "Братва, выручай!",
  "Помогите!") - and a radio line on the HUD: `Рация • <the camp> • <his name>` and what he says.
- **The answer**: `reply_delay` (4 s) later the base answers through his radio, under its hiss ("Отвечаю. Держитесь,
  высылаю отделение."; with the Mi-24 the pilots' radio chatter after it), with how many men are coming and when.
- **The squad**: `dispatch_<faction>` s after the call (the military 30, bandits 20, Monolith 15) they appear where
  the player does not see them - the faction's own base on the level (`from_<faction>`), else its other camps here,
  the level's changers, a ring 110-260 m out of sight - at least `spawn_min` (110 m) from the fight, on ground the
  level's AI map reaches, and set out for it, spread round the fight. A man who gets no nearer under script in
  `stuck_time` (6 s) goes on under his own AI with the attacker as his enemy and in his memory (the radio keeps him
  on him), and the game's own combat AI walks him to the fight (in this engine that is how they come in: takes
  reinforce_04/05); within `engage_dist` (40 m) or as soon as one sees the attacker he is let go to his own AI.
  Who comes is the level's own: its respawn sections (`config\creatures\spawn_sections.ltx`), so the outfits, guns
  and ranks are what the game gives that faction there - on Cordon soldiers and Spetsnaz, on the Garbage bandits,
  Duty at the Bar, Monolith in Pripyat (`[pm_reinforce_<level>]` in the ltx; our copies `pm_rf_<section>` keep them
  out of the camps' jobs on their way).
- **The Mi-24**: on Cordon and Agroprom (where the game has its own Mi-24s) the military's second call brings one too:
  it appears `heli_distance` (320 m) out, comes in at 30 m/s and, within 140 m, takes the attacker as its enemy and
  circles the fight (50 m round, 30 m over the highest ground) with its gun and rockets - the engine's own helicopter
  AI. Shot down, it burns and falls as the game's own do.
- **Escalation**: two more of the camp dead since the last call (`escalate_kills`), or the last squad wiped out,
  bring the next call - a bigger squad - `min_call_gap` (40 s) apart, at most `max_calls` (3) an alert, never more than
  `max_alive` (18) reinforcements alive on the level.
- **Calm and cooldown**: `calm_time` (75 s) with nobody of the camp seeing an enemy ends the alert; a camp that called
  then stays quiet for `cooldown` (600 s). The squads walk back the way they came and are released out of the player's
  sight (`despawn_dist`); a man who gets no nearer home in `home_stuck` (20 s) counts as back too. The Mi-24 flies off.

Alerts, calls, cooldowns and the squads on their way are kept in the saved game (the actor's pstor `pm_rf`); a squad
loaded on its way goes back.

Bot API (scripts):

- `pm_reinforce.camps()` - every watched camp: `{ id, name, title, community, type, pos, alert, state = "calm" |
  "alert" | "calling" | "called" | "cooldown", attacker (id), calls, casualties, online, caller (id), caller_name,
  cooldown (s left), eta (s until the nearest help arrives, 0 there, nil none), squads, called (ids) }`;
- `pm_reinforce.camp(id_or_name)` - one of them; `pm_reinforce.all_camps()` - every camp of the level, watched or
  not (`{ id, name, type, community, title, pos, members }`; `pm_reinforce.ready()` once the level's objects are swept);
- `pm_reinforce.squads()` - `{ key, camp, community, kind = "foot" | "heli", phase = "dispatch" | "spawn" | "move" |
  "fight" | "return" | "inbound" | "attack" | "leave" | "down" | "gone", step (the call), ids, alive, eta, from, spawn,
  target, dist }`;
- `pm_reinforce.called(camp)` - the ids of everyone called for it; `pm_reinforce.eta(camp)`;
- `pm_reinforce.call(camp, attacker_id)` - the camp radios now as if attacked (for scenes);
- `pm_reinforce.subscribe(fn)` / `unsubscribe(fn)` - `fn(event, data)` on `"alert"`, `"call"`, `"dispatch"`,
  `"arrive"`, `"heli_down"`, `"calm"`;
- `pm_reinforce.tune(key, value)` - any key of `[pm_reinforce]` for this game session (`dispatch_scale` multiplies
  every dispatch delay).

My Mods' **Radio Reinforcements** switch: no camp is watched, nobody calls; squads on their way are left to their own
AI, a Mi-24 flies off.

Not done: reinforcements by car. The engine has no AI driving a car along a path (the Niva is the player's only); it
would need an engine patch.

### Reboot instead of death (engine E74)

When the player's health runs out and a charge is left, the T-800 is not killed: he goes down and reboots.

- **The fall** (0-1.15 s): the knees give, he topples onto his side - the side with room (against a wall he slumps
  onto it) - facing the one who killed him; the head hits the ground and bounces. A red flash, the picture tears, the
  power drops out twice; КРИТИЧЕСКИЙ УРОН flashes, ОТКАЗ ПИТАНИЯ is typed.
- **Black** (to 3.6 s): the picture dies; the BIOS is typed over the black (CYBERDYNE SYSTEMS СЕРИЯ T-800 МОДЕЛЬ 101,
  АВАРИЙНОЕ ОТКЛЮЧЕНИЕ, ЗАПУСК С РЕЗЕРВНОГО КОНТУРА ПИТАНИЯ), relays clack, the heavy power-up hum starts.
- **The machine vision** comes back red and monochrome in steps while the diagnostics run line by line:
  НЕЙРОПРОЦЕССОР ОК ... ЭНЕРГОЯЧЕЙКА РЕЗЕРВ (the picture glitches), СЕРВОПРИВОДЫ 31 ИЗ 32 (a servo twitches the view),
  ГИДРАВЛИКА ДАВЛЕНИЕ 74%, ОПТИКА КАЛИБРОВКА (two zoom pulses, then ОК), БРОНЯ, БОЕВАЯ ЗАДАЧА НЕ ВЫПОЛНЕНА; a load
  bar; the reserve of reboots - or РЕЗЕРВНЫЙ КОНТУР ИЗРАСХОДОВАН and the countdown to the next; a bracket with the
  distance on each man coming to the body.
- **The world takes him for dead**: his health stays at 0 the whole time, so the game's own AI drops him as an enemy -
  nobody shoots at the body - and monsters leave it alone (a locked corpse); every other hostile stalker within 45 m is
  held where it stands, weapon ready, until he is up. The one who killed him and the nearest hostile stalker within
  45 m come to the body (running from farther than 14 m, the last metres at a walk): the first kneels beside it and searches it (SoC's own kneeling
  animation, the dynamite planting) and takes one small thing from the pack (food, medicine, ammunition - never what
  is in a slot), the second stands over it. The machine gets up only once the first has knelt a while (up to 16 s in
  all).
- **Getting up** (2.4 s, at 12 s): a servo jolt, up onto the knees in two pushes with pauses, then standing; the man at
  the body gets up off his knees, weapon up; СИСТЕМА ВОССТАНОВЛЕНА, ПРОДОЛЖЕНИЕ БОЕВОЙ ЗАДАЧИ. Health 50 %, the wounds
  closed, the weapon back in his hands; the looters are let go to their own AI - and see him standing.
- **The limit**: one charge, back after 300 s of play. With none left, or in a vehicle, the death is the game's own.
- **Saves**: the game can be saved during a reboot (its main menu is the living one's); loaded, the reboot goes on from
  where it was and spends no charge. The charges and the countdown are kept in the save (the actor's pstor `pm_rb_*`).

The sound is made by `tools/reboot_sfx.py` (numpy + ffmpeg, nothing recorded): the failure (a power-down sweep, a
breaker, the body's impact on the ground), relays, the power-up hum (a 50 Hz transformer drone swelling under an
inverter whine), three servo motors, the optics' zoom, the rise (a jolt, two hydraulic pushes, the climb, a foot set
down), back online. The HUD's lines by `tools/reboot_hud.py` (Consolas Bold, pale with a red glow, the series' style;
Pillow). Settings: `config/portal_mod/pm_reboot.ltx` (the charges and the recharge, the health he gets up with, the
phases' lengths, the eye over the ground lying - `eye_ground` 0.42 m, lower the grass hides everything - the roll, the
machine vision's colour `vision_color` / `vision_add` / `vision_noise`, how many come to the body and from how far).

Bot API - the engine (`level.*`):

- `level.pm_reboot_info()` - `"on= active= phase= t= total= fall= dark= vision= rise= total_max= charges= max=
  recharge= killer= gen= yaw= side= health= slot="` (phase 0 none, 1 the fall, 2 down - black, 3 the boot, 4 the rise;
  t s since the death; recharge s until the next charge);
- `level.pm_reboot_active()`, `level.pm_reboot_phase()`, `level.pm_reboot_time()` (-1 none), `level.pm_reboot_charges()`;
- `level.pm_reboot_trigger(killer_id, force)` - down now as if `killer_id` (-1: himself) had killed him; `force` puts a
  charge in if none is left. Never a real death: false (nothing happens) when switched off, no charge, in a vehicle
  or already down;
- `level.pm_reboot_set_charges(n, recharge_left)`, `level.pm_reboot_enable(on)` / `level.pm_reboot_enabled()`,
  `level.pm_reboot_extend(s)` (holds the rise, up to `total_max`), `level.pm_reboot_fx(kind, k)` (1 a servo twitch,
  2 a zoom pulse of k deg, 3 a glitch), `level.pm_reboot_reload()` (the ltx again).

Scripts (`pm_reboot.*`): `state()` - `{ on, active, phase, t, total, charges, max, recharge, killer, looters = {{ id,
state = "wait" | "go" | "kneel" | "stand" | "gone", role = "search" | "watch" }}, taken = { sections } }`;
`active()`, `charges()`, `trigger(killer, force)` (a game_object, an id or nil), `set_charges(n, recharge_left)`.

My Mods' **T-800 Reboot** switch: every death is the game's own (a reboot under way finishes).

Not done: the third-person body stays standing where he fell (the first-person view is the point; a replay or a
scene camera would show it).

### Machine vision (engine E76)

**J** turns on the T-800's own vision, in the game and in a replay (E53) from any of its cameras; J again turns it off.
It is drawn by the renderer itself, after the frame's own grade and before it goes out: no overlay, no After Effects.

**Modes** - **Shift+J** steps to the next one (its name shows for a moment), J keeps the last:

| Mode | What is on the screen |
|---|---|
| ТАКТИКА (the default, for play) | a faint red, nothing else of the grade; thin brackets only on enemies in sight, coloured by threat, with the distance; a compact card (threat and its reason, name, weapon) for the one under the crosshair. The game's own HUD and crosshair stay. With E70's two guns out its two targets keep only E70's brackets |
| АНАЛИЗ | the whole HUD below, as filmed |
| СКВОЗЬ СТЕНЫ | as ТАКТИКА, and the living within 60 m through walls too: their silhouettes in heat, a dashed box - the one mode that shows what is out of sight |
| ТЕПЛО | the world dimmed, bodies glowing by their own heat (only what is in sight), no text |

Each mode's look and parts are `[pm_vision_mode_<id>]` in `pm_vision.ltx` (the order: `modes`, the first one: `mode`,
a key of its own for the next one: `mode_key`). Below is АНАЛИЗ; while it is up the game's own HUD (minimap, bars,
news, crosshair) is put away, as in the AE takes, and comes back after.

- **The look** is the series' After Effects HUD's: the picture graded to a red tritone, scan lines (every 7.5 px at
  1080p, like the comp's S_ScanLines), a slow sweep bar, glow on the HUD and on what is hot, film grain, chromatic
  aberration growing toward the edges, a vignette. Short digital glitches tear it on a hit (by how much it took), on a
  target lock and while it boots.
- **Heat**: people and mutants glow by body heat from the frame's own heat buffer, so only what is in sight glows - a
  wall in front hides a man as it hides him from the eye; no wallhack. The dead cool down over 20 s. An invisible
  bloodsucker shows as a hot shape where it stands (its model stamped into the heat buffer, behind walls hidden too),
  with a dashed box, a heat reading and a scanner ring.
- **Targets**: every creature in sight within 120 m (rays from the eye to its head, chest and pelvis through the level;
  a wall, a car, a BTR, a crate or a slab between hides it, foliage and the level's invisible walls do not - the AI's
  own rule)
  gets brackets round all its bones, following them as it moves, falls or crawls; they spring onto it from wide with an
  overshoot. Each has its number (Ц-01 ...), its distance and a health bar. The priority target - the locked one, else
  the biggest threat - gets a card typed out with the game's own data: number and threat, the reason for it, name,
  faction and rank, weapon, health and distance.
- **Threat** is what can hurt this machine, by the T-800 armour's own rules (`pm_armor.script`'s lists, pushed into the
  engine): explosives and the Gauss rifle are ВЫСОКАЯ, КРИТИЧЕСКАЯ when aimed at him within the weapon's range, grenades
  in the pack a step up; bullets by how much the suit's wear lets through - a PM or a sawn-off НИЧТОЖНАЯ to НИЗКАЯ, an AK
  or a sniper rifle НИЗКАЯ, a PKM or the M134 СРЕДНЯЯ at most; rank and faction only nudge it. Mutants by species (a
  pseudogiant's blow high, the rest's bites at the melee factor, a controller's psi nothing), the wounded or given up
  and not aiming near zero, neutrals НЕТ; with the armour off (My Mods) plain lethality. The card says why, from the
  game's data: "9X18: НЕ ПРОБИВАЕТ БРОНЮ", "ОГ-7В: УГРОЗА КОРПУСУ", "БЛИЖНИЙ БОЙ: УРОН x0.15" (the species table and
  the ammo names in `pm_vision.ltx`). The lock and the card go to the biggest threat. The one nearest the crosshair is locked after
  0.4 s: a reticle closes on its head and ЗАХВАТ blinks. A kill: the box goes solid, a cross, ЛИКВИДИРОВАН.
- **The edges**: the mode (ОБЗОР / ЗАЧИСТКА / ЗАХВАТ ЦЕЛИ), power, servos and the count of hostiles and targets, a
  compass tape, a hex stream, a data column, the telemetry (azimuth, elevation, position, the clock), an event log typed
  as things happen, and after a hit the AE comp's **ВНЕШНИЕ ПОВРЕЖДЕНИЯ** box (hits counted up, the suit's and the
  endoskeleton's damage, how bad it is) for 8 s.

Settings and every word on the screen in `config\portal_mod\pm_vision.ltx` (the key, the range, the colours, the
look's strengths, `hide_game_hud` / `hide_crosshair`, the HUD's Russian text, the factions' and mutants' names; a text
with spaces goes in quotes, the game's ini reader drops spaces outside them). The font is Consolas like the AE HUD's,
rendered into an atlas by `tools/vision_font.py` from the user's own Windows fonts.

**For After Effects**: `level.vision_export(1)` draws the HUD layer alone over black with its alpha kept (screen it, or
key it, over the plate in AE for Sapphire's glows - the brackets sit exactly on the game's bones), `vision_export(2)`
the graded picture without the HUD, `vision_export(0)` both again.

Scripts and the bot: `pm_vision.targets()` - a table, one entry per target in sight: `id`, `num`, `name`, `faction`,
`rank`, `weapon`, `health` (0..1), `dist` (m), `threat` (0..1), `reason` (the card's line under the threat), `down`
(wounded or given up), `hostile`, `aiming` (its weapon on the robot),
`visible`, `monster`, `ghost`, `locked`, `primary`, `x`, `y` (its box's middle on the screen, 0..1); it works from a
coroutine too (`level.vision_targets()` gives the same table but only outside one: luabind puts a table it returns on
the main thread; `level.vision_targets_text()` is the raw list, a line per target, `key=value` by tabs).
`pm_vision.on(on)`, `pm_vision.toggle()`, `pm_vision.active()`, `pm_vision.available()` (an E76 engine and the switch
on); in the engine: `level.vision_on(on)`, `level.vision_toggle()`, `level.vision_active()`, `level.vision_info()` (a
line: the switch, on, the counts, the lock), `level.vision_tune(name, value)` (`tint`, `heat`, `scan_lines`, `grain`,
`aberration`, `vignette`, `glow`, `range`, `glitch`), `level.vision_export(mode)`, `level.vision_reload()` (reads
pm_vision.ltx again), `level.vision_switch(on)` (My Mods). The modes: `pm_vision.mode()`, `pm_vision.set_mode(id)`
(`tactic`, `analysis`, `walls`, `heat`), `pm_vision.modes()`; `level.vision_mode()`, `level.vision_set_mode(id)`;
`vision_info()` has `mode=`; `vision_tune` changes the mode that is up.

**A scene's own texts** (any mode; times in real seconds; a replay's scene re-issues them from its `replay_update` at
its own moments - the world stands still there; secs 0: until cleared):

| Call | |
|---|---|
| `pm_vision.card(id, lines, opts)` | his card's lines (a table or a string) under the number and threat; `opts.secs`, `opts.threat` (a word, or 0..1 for the vision's own word and colour), `opts.color` (`normal`, `hot`, `warm`: the threat line's), `opts.primary` (the card goes to him) |
| `pm_vision.tag(id, text, opts)` | a word over his brackets (`opts.secs`) |
| `pm_vision.say(text, opts)` | a line in the log; `opts.at = "center"`: a plate in the middle typed in, held `opts.secs` (2.5) and wiped; `opts.at` = a vector or a game object / id (`opts.bone`): the plate there with a mark |
| `pm_vision.stamp(id, text)` | his kill stamp instead of ЛИКВИДИРОВАН |
| `pm_vision.status(text, opts)` | the status line (the РЕЖИМ one), `opts.secs`; `status(nil)` gives it back |
| `pm_vision.clear(id)` | his card, tag and stamp; `clear()`: everything a scene put up, its hooks too |
| `pm_vision.on(event, fn)` | `acquire`, `lock`, `kill`, `lost`, `hit_actor`: `fn(e)` gets the target's data (`id`, `num`, `name`, `threat`, `dist`, `monster`, `default` - the vision's own line) and returns a log text, a card's lines (a table, with `secs`/`threat`/`color`/`primary`, `.log`, `.stamp`), `false` (nothing) or nil (the vision's own line); `on(event, nil)` gives it back |

```lua
-- the T-800 finds the man he came for
pm_vision.status("ЗАДАЧА: НАЙТИ СВИДЕТЕЛЯ", { secs = 8 })
pm_vision.card(witness:id(), { "ОБЪЕКТ: СВИДЕТЕЛЬ", "ПРИКАЗ: ЗАДЕРЖАТЬ" }, { threat = "ОСОБАЯ", color = "hot", primary = true })
pm_vision.on("kill", function(e)
	return { log = string.format("ЦЕЛЬ %d: ПРИКАЗ ВЫПОЛНЕН", e.num), stamp = "СПИСАН" }
end)
pm_vision.say("ВЫПОЛНИТЬ ПРИКАЗ", { at = "center", secs = 2.5 })
-- ... and when the scene is over
pm_vision.clear()
```

The texts are drawn in the HUD's font (cp1251; a script's own strings are that already, UTF-8 from elsewhere is turned
into it): a character it has not is left out and logged once, never drawn as garbage.

My Mods' **Machine Vision** switch turns it off in the engine (read from `mod_manager.ltx` when a level is made, set at
a level's start and on Apply): J does nothing and an open vision fades out.

### Vehicle ramming (engine E72)

The Niva, the other cars and the junk bike (E46, E51, E52) break what they are driven into, by their speed and mass:
plank, chain-link and concrete fence pieces, poles and lamps (E59), trees (E58), the construction site's walls on Wild
Territory (E54), crates, barrels, chairs and the other breakable props (E57), and door and gate leaves. The engine
(`xrGame/portal_mod_ram.cpp`) looks a little ahead of each moving car every frame: the car's box, lifted 0.3 m off the
ground and stretched along its velocity by `speed x 0.12 s + 0.35 m`, is queried against the level's collision. A wall
face it is about to meet that belongs to a breakable thing is broken before the car touches it - otherwise the solid
level would stop the car dead on the first physics step - and the car pays for it: the energy the thing takes
(`j_<kind>` joules a hit point in `config/portal_mod/pm_ram.ltx`) comes off its kinetic energy (`v' = v sqrt(1 -
paid / E)`), and the blow dents it (a strike of `paid x 1.2e-4`, never below the cars' own crash floor). What breaks
falls by the destruction's own physics: a fence piece is thrown over, a pole's top turns over its stump away from the
car, a tree comes down by its root in the car's direction, a wall's pieces go as rubble and the solver brings down what
they held. Horizontal faces never break (driving on slabs, roads and floors), wires are left to their poles, and what a
car cannot pay for stops it: a fence piece costs about 30-60 kJ, a concrete slab 90-100 kJ, a wooden pole 20 kJ, a
thin tree 15-40 kJ, a building's wall panel 30-80 kJ - a Niva at 50 km/h carries about 130 kJ. Props and doors are
physics objects and are met by contact (the car's own contact callback): a prop is struck by the reduced-mass energy of
the hit, a door or gate leaf rammed at 5 m/s or more (7 m/s for a leaf over 150 kg) comes off its hinge and flies on
with the car's speed; the door's scheme lets go of it and it stays off in the save (`pm_ram.script`, the actor's
pstor). Everything is logged as `* [ram]` lines with `level.ram_debug(true)`.

Ramming spots (`pm_ram.SPOTS`, for the bot and the lab; each with where to start, which way to drive and how fast):
- Wild Territory (`l06_rostok`), `stroyka`: the construction site's ground floor wall (E54's pieces); its start is
  found where the pieces stand (the longest open run of ground before the wall, both ways checked);
- every level's plank, chain-link and concrete fences (E59): the lab's `ram:fence` and `ram:concrete` find the nearest
  piece with 24 m of open ground before it (Army Warehouses' concrete fence round the Freedom base).

Bot API (scripts):

- `pm_ram.enabled()` - My Mods' switch;
- `pm_ram.spots(level_name)` - the level's spots: `{ { name, what, from = vector, dir = vector, kmh } }` (drive from
  `from` along `dir` at `kmh` or more; the car's own driving is the cars' API, E46);
- `pm_ram.last_events` - the last 64 things cars broke: `{ kind = "statics" | "tree" | "piece" | "prop" | "door", id,
  pos = vector, kj = energy taken, v0, v1 = the car's speed before and after (m/s), t = time_global() }`;
- the engine's side: `level.ram_events()` (`"kind|id|x|y|z|kJ|v0|v1;..."` since the last call - the script reads it
  each update), `level.ram_info()` (counters), `level.ram_debug(on)`, `level.pm_feature_set("ram", on)`,
  `level.pm_feature("ram")`.

My Mods' **Vehicle Ramming** switch stops it in the engine (its own switch, read from `mod_manager.ltx`'s `ram` line
when a level is made and set from the script at a level's start and on Apply): cars stop at fences and walls as in the
game itself. The destruction switch stops the breaking of walls, fences, poles, trees and props too (doors still come
off).

### Breakable lights (engine E75)

The engine (`xrGame/portal_mod_lights.cpp`) lets rounds kill the lights of any level. Under OGSR's renderer a level's
lights are its `hanging_lamp` objects (the level's compiled lights are baked into its lightmaps): a lamp with a model
of its own, its bulb on a light bone (the Bar: 51 - wall, ceiling and street lamps), or a bare light the level's
designers put into one of the level's own fixtures (the Bar: 9). A round that passes within 0.16 m of a lamp's bulb
(0.22 m of a bare light), or hits the level within 0.4 m of one (its fixture), breaks it: the light goes out with a
last flash, glass flies (`hit_glass_01`, the bottle burst), sparks with the electric pop and crackle, and the level's
hemi lights next to it (they light only creatures) go out too. A bare light inside one of E59's lamps or on a pole E59
brings down flickers out with it, and shooting it drops that lamp. A broken lamp stays dark: its health 0 is written
into the save (the lamp's own server object) and scripts can't turn it on again.

Head torches: a stalker's lit torch is a 7.5 cm target at its lens (it rides on his head). A round that meets it stops
in it: the torch goes out for good (condition 0, kept in saves), sparks, and the stalker flinches (a light knock, he
knows who shot) but lives. A round into his head right at the torch takes it too.

The player's torch: an enemy round in the head (55 %), the neck (35 %) or the chest (8 %) breaks it a step - whole,
then flickering (a loose contact: bursts of dropouts, now and then a long one, with a crackle), then dead. The repair:
switch it on after 8 s with no enemy round - 3 s of fiddling (the light off, clicks), then it is whole and lit;
switched on under fire, a flickering torch comes on flickering and a dead one only clicks. The damage stays with the
torch (its condition, in saves). Values in `config/portal_mod/pm_lights.ltx`.

Not covered: projectors (`CProjector`, not on SoC's levels), lights with no lamp to shoot; blasts break lamps only
through the game's own hanging-lamp health.

Bot API (scripts):

- `pm_lights.near(pos, radius)` - `{ {id, kind = "lamp" | "light", state = "on" | "off" | "broken" | "dying", pos,
  range, dist}, ... }`, nearest first; `pm_lights.lit_count(pos, radius)`;
- `pm_lights.torches(pos, radius)` - stalkers wearing a torch: `{ {npc_id, torch_id, state = "on" | "off" | "broken",
  pos (its lens), dist}, ... }`; `pm_lights.torches_on(pos, radius)` - `{ npc_id, ... }` of the lit ones;
- `pm_lights.actor_torch()` - `"none" | "ok" | "flicker" | "dead" | "repair"`;
- `pm_lights.break_light(id)`, `pm_lights.break_torch(npc_id)`, `pm_lights.torch_pos(npc_id)`, `pm_lights.info()`;
- the engine's side: `level.lights_near(pos, radius)` (`"id|kind|state|x|y|z|range|dist;..."`),
  `level.lights_torches(pos, radius)` (`"npc|torch|state|x|y|z|dist;..."`), `level.lights_info()`,
  `level.lights_break(id)`, `level.lights_torch_break(id)`, `level.lights_torch_pos(id)`, `level.lights_actor_torch()`,
  `level.lights_actor_torch_damage()`, `level.lights_actor_torch_repair()`, `level.lights_enable(on)`,
  `level.lights_enabled()`, `level.lights_debug(true)` (a log line for each round that finds a light).

My Mods' **Breakable Lights** switch stops it in the engine (its own switch, read from `mod_manager.ltx`'s `lights` line
when a level is made and set from the script at a level's start and on Apply): nothing new breaks, every torch works
as a whole one (its damage is kept for when it is switched on again); broken lamps stay dark.

## My Mods

The main menu has a **My Mods** button (between Save and Options). It opens a window with a switch for each mod. Apply
saves the switches to `mod_manager.ltx` in the game's app data folder, never into a save. A switched-off mod only stops
acting: its keys do nothing, its scripts are not updated, its hooks do not fire. Its items and config sections stay in
the game, so every save loads with any combination of switches. The window shows nine switches a page; `<` and `>`
under them turn the pages (the page count between them).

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
| NPC Wounds | stalkers take hits as in the game itself: no limp, fall, dropped weapon, surrender or calls for help; those down or surrendered are let go |
| Radio Reinforcements | no camp is watched and nobody calls; squads on their way are left to their own AI, a Mi-24 flies off |
| Split Targeting | with a gun in each hand both guns aim at the crosshair again: no second target, no brackets, the left gun does not turn |
| T-800 Reboot | every death is the game's own (a reboot under way finishes) |
| Machine Vision | J does nothing; an open vision fades out and the game's own HUD comes back |
| Vehicle Ramming | cars stop at fences, poles, trees and walls as in the game itself; doors and props hold (what was broken stays broken) |
| Breakable Lights | rounds pass lamps and head torches as in the game itself; every torch works as a whole one; broken lamps stay dark |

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
back, a pause and scrubbing back, the bullet camera on the first bullet that hit a bandit), `replay:hands` (engine
E53d: an AK burst, a reload, aiming down the sights, a pistol, two pistols, recorded in first person and played back
on the take's camera with the hands - 1x, x0.25, frame by frame, the hands off and on with G and from Lua, none on
another camera by default, with the machine vision and its export; `tools/hands_check.py` sets the live frames
beside the replay's). `destruct` (engine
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
of air); the probe counts only faces of the piece's own materials: the level's other things inside its
box - Escape's invisible wall over a plank fence from 1.5 m up, a metal frame beside a concrete post - are named in the
log and not counted). `destruct:craters` (engine E60, any level with open soil, the save's spot - save `agro`: an F1 on flat soil with
nothing standing within 3 m digs a crater, the ground's collision under it lower; the player put at its middle comes to
rest in it; a second F1 there deepens it; 45 AK-74 rounds into the ground a few metres off dig a pit (its deepest point
within 0.6 m of the aim, the rounds spread); PASS when all four), `destruct:sheets` (engine E60, a level with tin, steel plate or slate 3-12 m from the save's spot: the AK-74 at
eight spots of a sheet; PASS when all but two opened a hole of their own), `destruct:glass` (engine E61, a level with
panes within 300 m of the save's spot - save `bar`: one AK-74 round from 6 m at the nearest pane in plain sight, the
collision of its row's panes probed before and after; an F1 2.5 m before another; PASS when the round took one pane
(that one or the one beside it) with none of its collision left and the F1 shattered the other), `destruct:breach` (engine E62, a level with a thin wall 2-7 m from a walkable spot within 240 m
of the save's, no fence or pole of the statics within 6 m - save `agro`: an F1 0.35 m before its face at its foot, a second at the same spot, rays through the hole on a grid, the
player crouching and walking at it for 3.5 s - through or stopped is logged; PASS when the first breached it with a ray
through and the second kept or widened it). `wounds` (engine E71, any level, from open flat ground near the save's spot with no stalker within 90 m - save `svalka`;
every round a script hit of an AK round's power, 0.35: a loner walking on his own (no script control), filmed from his
side, takes a round in his left calf (given as his own, so he walks on) - PASS when he limps and is slower by a fifth;
a bandit fighting the player takes rounds in his right thigh until his leg goes (two) - PASS when 4 s after he sat
wounded his pelvis is under 0.5 m over the ground and his hands empty, his comrade 9 m off logged; a bandit with a PM given to him takes a round in his right forearm - PASS when the weapon he held lies on the ground and in 14 s he holds one again (drawn or picked up); a bandit takes rounds in the chest
with the surrender chance set to 1 - PASS when he gives up and still lies wounded (pelvis under 0.5 m) and alive 14 s
later; My Mods' NPC Wounds switched off - PASS when a loner's leg round leaves him walking as before and the engine records
nothing; saved as `pm_wounds_test` while a loner limps and loaded - PASS when no wound is left and a new round lames him
again; `wounds:limp`, `wounds:down`, `wounds:arm`, `wounds:surrender`, `wounds:switch`, `wounds:save` for one part). `reboot` (engine E74, any level, from open flat ground near the save's spot - save `all`:
three bandits 22 m off open fire on the player in god mode, after 3 s of it he goes down as if the nearest had killed him
(`level.pm_reboot_trigger`); PASS when the phases run in order with the eye under 0.6 m over the ground, no bandit fires
while he is down, the first looter kneels within 2.5 m of the body and he stands up alive with about half his health and
one charge less), `reboot:save` (down the same way, the game saved 6 s into the reboot and loaded back: PASS when the
reboot goes on from about where it was, no charge spent by the load, and he stands up), `reboot:all` (both in one game start: the
first, then down again with the save and the load; one result for each).
`vision` (engine E76, Cordon - save `all`:
three bandits 13-22 m off on open ground; the vision turned on by its key J, the boot, the view swept across them and
held on each - the lock, the card - with single AK rounds until he falls (helped by a script hit after 2.5 s, logged),
the third shooting at the robot; then a bloodsucker 14 m off going invisible as it attacks: its heat shape; PASS when
a bandit went down and the ghost was read out as heat), `vision:fight`, `vision:ghost`, `vision:replay` (the fight
recorded and played back from an orbiting camera with the vision on: PASS when the replay's puppets were read out),
`vision:export` (the HUD layer alone over black, then the plate without it), `vision:threat` (a lineup - a bandit
novice with a PM, a bandit with a sawn-off close by, a soldier with an AK, a Monolith fighter with an RPG-7, a soldier
master with an SVD far out, a blind dog - each locked in turn and its card logged: PASS when the RPG man's threat is
far over the rest, the PM's НИЧТОЖНАЯ or НИЗКАЯ and the card on the RPG man), `vision:modes` (a bandit in the open and
one behind a wall, each mode by its key: PASS when ТАКТИКА and АНАЛИЗ show only the one in sight and СКВОЗЬ СТЕНЫ the
hidden one too), `vision:cover` (a bandit 15 m off in the open, then a BTR put broadside between: PASS when he is a
target, then not one (behind in СКВОЗЬ СТЕНЫ), then a target again when it is gone), `vision:script` (a scene's texts
on two bandits: a status line, its own card and a tag, a plate in the middle, one on a head, on("kill") turning the kill line and stamp into its own: PASS when each is up while it
should be and gone after).
`lights` (engine E75, any level at night - save `bar`, the hour set to 23: every light within 400 m logged; the densest
cluster of lit lights with a spot among them outside the level's no-weapon zones (the Bar's 100 Rads hides the weapon);
My Mods' Breakable Lights switched off and two AK rounds at the nearest lit bulb - PASS when it stays lit - then on
again; the AK one round at a time at each lit bulb in plain sight, then at those seen through a mesh or bars, up to
three rounds each - PASS when two or more broke and no more than a third of the room is lit; a stalker held by script
4-9 m off with his torch on, in plain sight (nine rays round his head reach it: a grate in between stops every round),
single rounds at its lens - PASS when it is broken and he lives; the player's torch broken
by two enemy rounds (`level.lights_actor_torch_damage`) - flickering, then dead, switched on under fire still dead,
then the torch key out of fire - PASS when it repairs and is whole 3.5 s later; the switch off, saved as
`pm_lights_test` and loaded - PASS when the broken lights and the stalker's torch are still broken and the engine's
switch loaded off), `lights:scan`, `lights:room`, `lights:torch`, `lights:actor` for one part.
`dualaim` (engine E70, save `all`: the T-800 with two Desert Eagles, two bandits held standing 11 m off - one ahead,
one 34 deg to the left - the view on the one ahead, single shots until both are down; then two AK-74s, the trigger
held - PASS when both fall within 0.8 s, the one ahead the right gun's and never the left gun's), `dualaim:pistols`,
`dualaim:rifles` for one, `dualaim:mark` (the auto lock, the middle mouse button, the bot's set and clear),
`dualaim:honest` (a bandit behind a wall never locked), `dualaim:tp` (E70b: the same under a scene's camera - the
left arm onto the left man, its rounds from its own muzzle), `dualaim:load` (a save loaded with two guns out).
`all` (every feature in development at once - one build of the whole engine tree, one game, save `all` on Cordon; this
module's own parts put the player back on the save's spot, open ground at (-149.8, -4.9, -49.7), first): the parts run
one after another in the same game - `vision:fight`, `dualaim:pistols`, `wounds:down`, `destruct:statics`,
`lights:actor`, the AI's enmity checked (`self:enemy`: a bandit spawned 14 m ahead, made hostile as E74's test makes
its bandits, must take the player as his best enemy within 12 s; a fresh spawn may stand with his back to the player
and never turn in silence, so unseen in 3 s he is given the player as seen - what is checked is the enmity, before and
after the reboots), `reboot`, `self:enemy` again, a second reboot in the same game (`self:reboot2`: down by
`pm_reboot.trigger`, PASS when the eye goes under 0.6 m and he is up after it), `self:enemy`, `reinforce` (last: it
leaves the military hostile). A part's own lines are logged as `ALLTEST part <name> ...`, its result as
`ALLTEST part <name> => PASS|FAIL ...`, the whole as `AUTOTEST RESULT PASS|FAIL (all) <part> <result>; ...`. Every My
Mods switch is turned on first, and the save's dawn (05:30) is turned to noon once, the T-800 fed, watered and in god
mode for the jump (the actor's condition update stands in god mode, so the hours of hunger are not charged to his
health). Between two parts the player is put out of a car, the stalkers and mutants that part made within 150 m are
released (logged), his weapons taken, the HUD and the camera given back, the vision turned on again if a part left it
off, his health, food and water filled and the state of every feature logged (`ALLTEST state <part> ...`); a part gets
at most 7 minutes; a part's own time jump of more than 4 hours is not made (a full day starved the T-800 into a
reboot). `all:<part>+<part>...` runs those parts only (`+`: `;` starts a comment in the ltx), e.g.
`all:vision:fight+reboot`; `self:reboot2dual` is the second reboot with an AK-74 in each hand.
