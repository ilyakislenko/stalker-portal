-- portal-mod E76: the machine vision's HUD layer (glyphs and bars of textures\portal_mod\pm_vision_font), premultiplied
function element_0(shader, t_base, t_second, t_detail)
	shader:begin("pm_vision_hud", "pm_vision_hud")
		:fog(false)
		:zb(false, false)
		:blend(true, blend.one, blend.invsrcalpha)
	shader:dx10texture("s_base", "portal_mod\\pm_vision_font")
	shader:dx10sampler("smp_rtlinear")
end
