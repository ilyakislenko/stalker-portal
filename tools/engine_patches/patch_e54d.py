"""portal-mod engine patch E54d: a destructible building's lateral stability, and the destruction kept in the saved game
(on top of E54, patch_e54.py, E54b and E54c; the logic is in e54/portal_mod_destruct.cpp, copied to xrGame).

Lateral stability (all in the module): after 13 RPG rockets the construction site's bare columns stood (take
destruct_11) - the solver checked a stack's contacts for compression only and let go of what broke with no tilt, so
anything let go sat balanced on what was under it. Now every piece leans with [pm_destruct] sway of its weight sideways
(a building's imperfections) and a blast pushes the pieces near it sideways (explosion_lateral, N per m2 of a piece's
side); side bonds brace a piece along their direction, what is not braced goes down the stack, and a stack tips over its
contact below once that moment passes the weight above times half the contact's depth plus its tensile strength
(strength_tension, which also holds what hangs under a piece). A toppled stack is let go spinning over its edge
(topple_spin), anything else let go rocks a little (release_spin): a slender stack goes over, a squat one rocks back.
A contact whose pieces lie more over each other than beside (centres 1.5 x as far apart in height as across) counts as
vertical whatever the cut's rough faces say - those read as side contacts and braced the columns. Past
max_moving_bodies bodies moving at once, a small part (two pieces, under 0.8 m3) breaking off on landing crumbles to
rubble instead of going on as a body (a whole building coming down was 100+ bodies and frames of 130 ms).

The saved game: each level's destruction (pieces gone and their hit points, broken bonds, the falling or lying islands
where they are, holes) is kept in memory across level changes and written beside the save as <save>.sav.destruct:
  CALifeStorageManager::save   after the save file is written: portal_mod_destruct::save_game(its path)
  CALifeStorageManager::load   once the save file is read: portal_mod_destruct::load_game(its path)
  CALifeUpdateManager::new_game portal_mod_destruct::load_game(nullptr) - nothing destroyed
The first frame on a level puts its state back (portal_mod_destruct::update). OGSR loads a save on the same level
without reloading the level (CLevel, the physics world and the collision model stay): every load bumps a generation,
and update() first makes the building whole again from the kept triangles (rebuild), then applies the save.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e54", HERE / "patch_e54.py")
e54 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e54)
MARK = "portal-mod E54d"

INCLUDE = '#include "portal_mod_destruct.h" // portal-mod E54d: the destruction beside the saved game\n'


def main():
    e54.copy_module()
    e54.patch(r"xrGame\alife_storage_manager.cpp", [
        ('#include "level.h"\n', "after", INCLUDE),
        ("    FS.w_close(writer);\n", "after",
         "    portal_mod_destruct::save_game(temp); // portal-mod E54d: <save>.sav.destruct - what was destroyed on each level\n"),
        ("    FS.r_close(stream);\n", "after",
         "    portal_mod_destruct::load_game(file_name); // portal-mod E54d: the destruction saved with it (none: nothing destroyed)\n"),
    ], mark=MARK)
    e54.patch(r"xrGame\alife_update_manager.cpp", [
        ('#include "level.h"\n', "after", INCLUDE),
        ('    Msg("* Creating new game...");\n', "after",
         "    portal_mod_destruct::load_game(nullptr); // portal-mod E54d: a new game - nothing destroyed anywhere\n"),
    ], mark=MARK)


if __name__ == "__main__":
    main()
