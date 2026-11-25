// portal-mod E76: the HUD layer's quads in screen pixels (no half-pixel shift: glyphs land texel on pixel)
#include "common.h"

v2p_TL main(v_TL_positiont I)
{
    v2p_TL O;
    O.HPos.x = I.P.x * screen_res.z * 2 - 1;
    O.HPos.y = (I.P.y * screen_res.w * 2 - 1) * -1;
    O.HPos.zw = float2(0, 1);
    O.Tex0 = I.Tex0;
    O.Color = I.Color.bgra;
    return O;
}
