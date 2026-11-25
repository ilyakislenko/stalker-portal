-- portal-mod E76: a creature with no heat of its own in the G-buffer (an invisible bloodsucker) stamped into the heat
-- buffer by its geometry: depth-tested, no depth written (made once for each skinning mode)
function element_0(shader, t_base, t_second, t_detail)
	shader:begin("pm_vision_ghost", "pm_vision_ghost")
		:fog(false)
		:zb(true, false)
		:blend(false, blend.one, blend.zero)
end
