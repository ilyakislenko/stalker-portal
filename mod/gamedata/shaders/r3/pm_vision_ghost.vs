// portal-mod E76: a ghost's vertex: its place and how much it faces the camera (view-space normal)
#include "common.h"
#include "skin.h"

struct v2p_g
{
    float3 n : TEXCOORD0; // view-space normal
    float4 old : TEXCOORD1; // keeps sbones_array_old in use (CSkeletonX fills both arrays)
    float4 hpos : SV_Position;
};

v2p_g _main(v_model v, float4 p_old)
{
    v2p_g o;
    o.hpos = mul(m_WVP, v.P);
    o.hpos.xy = get_taa_jitter(o.hpos);
    o.n = mul((float3x3)m_WV, v.N);
    o.old = mul(m_WVP, p_old);
    return o;
}

#ifdef SKIN_NONE
v2p_g main(v_model v) { return _main(v, v.P); }
#endif
#ifdef SKIN_0
v2p_g main(v_model_skinned_0 v) { v_model m = skinning_0(v); return _main(m, m.P_old); }
#endif
#ifdef SKIN_1
v2p_g main(v_model_skinned_1 v) { v_model m = skinning_1(v); return _main(m, m.P_old); }
#endif
#ifdef SKIN_2
v2p_g main(v_model_skinned_2 v) { v_model m = skinning_2(v); return _main(m, m.P_old); }
#endif
#ifdef SKIN_3
v2p_g main(v_model_skinned_3 v) { v_model m = skinning_3(v); return _main(m, m.P_old); }
#endif
#ifdef SKIN_4
v2p_g main(v_model_skinned_4 v) { v_model m = skinning_4(v); return _main(m, m.P_old); }
#endif
