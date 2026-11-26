-- portal-mod E76, the walls mode: a living thing within range stamped into the heat buffer's blue by its geometry with
-- no depth test (through walls; the G-buffer leaves the blue at 0, the pass writes the blue alone). Made once for each
-- skinning mode
function element_0(shader, t_base, t_second, t_detail)
	shader:begin("pm_vision_ghost", "pm_vision_wall")
		:fog(false)
		:zb(false, false)
		:blend(false, blend.one, blend.zero)
end
