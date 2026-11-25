"""portal-mod engine patch E54c: a destructible building's standing pieces lit like the rest of the level (on top of E54,
patch_e54.py, and E54b).

Once the building comes apart its pieces are drawn as models, and a model's ambient (hemi) light and sun factor come
from CROS_impl: rays from the middle of the model to the sky over the static collision model. The pieces' own
triangles are in that model (E54 puts them there for bullets, chips and the player), so every ray from inside a piece
met the piece itself: hemi 0, and whatever stood in shade drew black next to the level's lightmapped walls (lab take
destruct_07). A piece's renderable says so (pROS_Allowed == 2, set by xrGame/portal_mod_destruct.cpp's PieceVis) and
traces nothing: it takes the open sky (the hemi cube) scaled by [pm_destruct] light_sky (0.55: the open sky alone drew
the pieces white beside the level's lightmapped walls, take destruct_10) and the sun; the sun's shadow maps still have
the pieces shade each other and the level them. (Its rays past the pieces' triangles - its own or all of them - gave each piece its own
share of sky from wherever its middle was: the walls came out a patchwork of light and dark cells, takes destruct_08
and _09.)
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e54", HERE / "patch_e54.py")
e54 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e54)
MARK = "portal-mod E54c"

HELPER = """
// portal-mod E54c: a destructible building's piece (xrGame/portal_mod_destruct.cpp sets pROS_Allowed to 2) traces no light:
// its rays started inside it and the pieces' triangles are in the static collision model, so it drew black in shade, and
// past them each piece took its own share of sky from wherever its middle was - a patchwork of light and dark cells.
// Every piece takes the open sky, scaled by [pm_destruct] light_sky (the level's lightmaps have the building's own shade in
// them, the open sky alone drew it white), and the sun; the sun's shadow maps still have them shade each other.
static thread_local bool pm_ros_piece{};
static float pm_ros_piece_sky()
{
    static const float k = pSettings->line_exist("pm_destruct", "light_sky") ? pSettings->r_float("pm_destruct", "light_sky") : 0.55f;
    return k;
}
"""


def main():
    e54.copy_module()
    e54.patch(r"Layers\xrRender\LightTrack.cpp", [
        ('#include "../../xr_3da/environment.h"\n', "after", HELPER),
        ("    const bool bFirstTime = (0 == result_count);\n", "after",
         "    pm_ros_piece = O->renderable.pROS_Allowed == 2; // portal-mod E54c\n"),
        ("            sun_value = !(g_pGameLevel->ObjectSpace.RayTest(position, direction, 500.f, collide::rqtBoth, &cache_sun, _object)) ? 1.f : 0.f;\n",
         "replace",
         "            sun_value = pm_ros_piece || !(g_pGameLevel->ObjectSpace.RayTest(position, direction, 500.f, collide::rqtBoth, &cache_sun, _object)) ? 1.f : 0.f; // portal-mod E54c\n"),
        ("            result[sample] = !g_pGameLevel->ObjectSpace.RayTest(position, direction, 50.f, collide::rqtStatic, &cache[sample], _object);\n",
         "replace",
         "            result[sample] = pm_ros_piece || !g_pGameLevel->ObjectSpace.RayTest(position, direction, 50.f, collide::rqtStatic, &cache[sample], _object); // portal-mod E54c\n"),
        ("    hemi_value *= ps_r2_dhemi_sky_scale;\n", "replace",
         "    hemi_value *= ps_r2_dhemi_sky_scale * (pm_ros_piece ? pm_ros_piece_sky() : 1.f); // portal-mod E54c\n"),
        ("            accum_hemi(hemi_cube, Fvector3().set(hdir[it][0], hdir[it][1], hdir[it][2]), ps_r2_dhemi_sky_scale);\n", "replace",
         "            accum_hemi(hemi_cube, Fvector3().set(hdir[it][0], hdir[it][1], hdir[it][2]), ps_r2_dhemi_sky_scale * (pm_ros_piece ? pm_ros_piece_sky() : 1.f)); // portal-mod E54c\n"),
    ], mark=MARK)


if __name__ == "__main__":
    main()
