-- portal-mod E76: the HUD layer (rgb) and the heat buffer (a) down to a quarter for the glow
function element_0(shader, t_base, t_second, t_detail)
	shader:begin("stub_screen_space", "pm_vision_down")
		:fog(false)
		:zb(false, false)
	shader:dx10texture("s_pm_hud", "$user$pm_vhud")
	shader:dx10texture("s_heat", "$user$heat")
	shader:dx10sampler("smp_rtlinear")
end
