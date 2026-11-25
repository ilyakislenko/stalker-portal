-- portal-mod E76: the glow's separable blur, quarter size: element 0 reads pm_vq0, element 1 reads pm_vq1
function element_0(shader, t_base, t_second, t_detail)
	shader:begin("stub_screen_space", "pm_vision_blur")
		:fog(false)
		:zb(false, false)
	shader:dx10texture("s_pm_src", "$user$pm_vq0")
	shader:dx10sampler("smp_rtlinear")
end

function element_1(shader, t_base, t_second, t_detail)
	shader:begin("stub_screen_space", "pm_vision_blur")
		:fog(false)
		:zb(false, false)
	shader:dx10texture("s_pm_src", "$user$pm_vq1")
	shader:dx10sampler("smp_rtlinear")
end
