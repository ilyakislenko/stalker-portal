"""Weather a downloaded model (glTF) in Blender: rust, chipped and faded paint, grime in the cavities, mud low down, dust on
top - baked into its base colour textures, so the game (which only reads a diffuse texture) gets the old look.

User, 2026-11-24, on the Sketchfab bikes: «слишком красивые, будто только-только с автосалона. Нужно сделать их
обшарпанными, ржавыми». The game's own rust (textures\\mtl\\mtl_rusty_0.dds, unpacked into _gen\\ogf_src) is box-projected
where the paint is gone.

  blender -b --factory-startup --python tools/weather_blender.py -- --in model.gltf --out DIR
      [--res 2048] [--seed 1] [--rust 1.0] [--mud 1.0] [--tris 15000] [--preview-only]

Writes DIR/before.png and DIR/after.png (same camera; "after" shows only what the game will see: the baked colour, no
metal shine), DIR/textures/<material>_old.png and DIR/weathered.glb (baked materials; decimated to --tris if given).
How strong each layer is, per material: names with tyre/rubber/seat/glass/lens get no rust (dirt and dust only).
Rust also skips near-black texels (rubber and black plastic in a shared atlas).
"""
import argparse
import math
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

RUST_TEX = Path(r"E:\github\stalker-portal\_gen\ogf_src\textures\mtl\mtl_rusty_0.dds")
NO_RUST = re.compile(r"tyre|tire|rubber|shin|seat|leather|glass|lens|light|lamp|rezin|guma", re.I)


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=int, default=2048)
    ap.add_argument("--seed", type=float, default=1.0)
    ap.add_argument("--rust", type=float, default=1.0)
    ap.add_argument("--mud", type=float, default=1.0)
    ap.add_argument("--tris", type=int, default=0)
    ap.add_argument("--length", type=float, default=2.2, help="scaled so its longest side is this (m); 0 keeps it")
    ap.add_argument("--preview-only", action="store_true")
    return ap.parse_args(argv)


def node(nt, kind, x=0, y=0, **props):
    n = nt.nodes.new(kind)
    n.location = (x, y)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def link(nt, a, b):
    nt.links.new(a, b)


def math_node(nt, op, a, b=None, x=0, y=0, clamp=True):
    n = node(nt, "ShaderNodeMath", x, y, operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            link(nt, v, n.inputs[i])
    return n.outputs[0]


def map_range(nt, v, a, b, c=0.0, d=1.0, x=0, y=0):
    n = node(nt, "ShaderNodeMapRange", x, y, clamp=True)
    link(nt, v, n.inputs["Value"])
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = c, d
    return n.outputs["Result"]


def mix_rgb(nt, fac, a, b, blend="MIX", x=0, y=0):
    n = node(nt, "ShaderNodeMix", x, y, data_type="RGBA", blend_type=blend, clamp_result=True)
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = v
        else:
            link(nt, v, sock)
    return n.outputs[2]


def noise(nt, coord, scale, detail=8.0, rough=0.6, seed=0.0, x=0, y=0):
    n = node(nt, "ShaderNodeTexNoise", x, y)
    n.noise_dimensions = "4D"
    link(nt, coord, n.inputs["Vector"])
    n.inputs["W"].default_value = seed
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n.outputs["Fac"]


def socket_source(bsdf, name):
    s = bsdf.inputs[name]
    return (s.links[0].from_socket if s.is_linked else None), s.default_value


def find(nt, kind):
    return next((n for n in nt.nodes if n.bl_idname == kind), None)


def weather_material(mat, box, rust_img, a):
    """Rewires the Principled BSDF's colour, metallic and roughness through the weathering layers (in place)."""
    nt = mat.node_tree
    bsdf = find(nt, "ShaderNodeBsdfPrincipled")
    if not bsdf:
        return False
    col_src, col_val = socket_source(bsdf, "Base Color")
    met_src, met_val = socket_source(bsdf, "Metallic")
    rgh_src, rgh_val = socket_source(bsdf, "Roughness")
    rust_k = 0.0 if NO_RUST.search(mat.name) else a.rust
    X = -1400
    tc = node(nt, "ShaderNodeTexCoord", X, -900)
    geo = node(nt, "ShaderNodeNewGeometry", X, -1100)
    obj = geo.outputs["Position"]  # world space: the same scale on every part (the model is scaled to metres first)

    base = col_src or node(nt, "ShaderNodeRGB", X, 200).outputs[0]
    if not col_src:
        base.node.outputs[0].default_value = col_val
    # metal-ness as a 0..1 mask (a texture's channel or the constant)
    if met_src:
        metal = map_range(nt, met_src, 0.4, 0.6, x=X + 200, y=-300)
    else:
        metal = None
    metal_k = 1.0 if (not met_src and met_val >= 0.5) else 0.0

    # ---- masks
    blobs = map_range(nt, noise(nt, obj, 3.2, 12, 0.68, a.seed, X + 200, -700), 0.47, 0.56, x=X + 400, y=-700)
    patches = map_range(nt, noise(nt, obj, 1.1, 6, 0.55, a.seed + 5, X + 200, -800), 0.5, 0.6, x=X + 400, y=-800)
    blobs = math_node(nt, "MAXIMUM", blobs, patches, x=X + 600, y=-750)
    # rust runs: the same noise stretched down the height (streaks under the patches)
    runs_mp = node(nt, "ShaderNodeMapping", X + 200, -950)
    link(nt, obj, runs_mp.inputs["Vector"])
    runs_mp.inputs["Scale"].default_value = (9.0, 9.0, 0.9)
    runs = map_range(nt, noise(nt, runs_mp.outputs[0], 1.0, 4, 0.5, a.seed + 9, X + 400, -950), 0.56, 0.68,
                     x=X + 600, y=-950)
    runs = math_node(nt, "MULTIPLY", runs, 0.75, x=X + 800, y=-950)
    blobs = math_node(nt, "MAXIMUM", blobs, runs, x=X + 1000, y=-800)
    speck = map_range(nt, noise(nt, obj, 38, 4, 0.5, a.seed + 3, X + 200, -500), 0.55, 0.7, x=X + 400, y=-500)
    bevel = node(nt, "ShaderNodeBevel", X + 200, -1300, samples=8)
    bevel.inputs["Radius"].default_value = 0.012
    dot = node(nt, "ShaderNodeVectorMath", X + 400, -1300, operation="DOT_PRODUCT")
    link(nt, bevel.outputs[0], dot.inputs[0])
    link(nt, geo.outputs["Normal"], dot.inputs[1])
    edge = map_range(nt, dot.outputs["Value"], 0.985, 0.85, x=X + 600, y=-1300)  # 0 flat .. 1 on an edge
    chips = math_node(nt, "MULTIPLY", edge, map_range(nt, noise(nt, obj, 14, 6, 0.6, a.seed + 7, X + 400, -1500),
                                                        0.42, 0.55, x=X + 600, y=-1500), x=X + 800, y=-1400)
    ao = node(nt, "ShaderNodeAmbientOcclusion", X + 200, -1700, samples=12)
    ao.inputs["Distance"].default_value = 0.06
    cavity = map_range(nt, ao.outputs["AO"], 0.9, 0.35, x=X + 400, y=-1700)  # 1 deep in a crevice
    sep = node(nt, "ShaderNodeSeparateXYZ", X + 200, -1900)
    link(nt, geo.outputs["Position"], sep.inputs[0])
    zmin, zmax = box[0].z, box[1].z
    low = map_range(nt, sep.outputs["Z"], zmin + 0.42 * (zmax - zmin), zmin, x=X + 400, y=-1900)
    mud_n = map_range(nt, noise(nt, obj, 6, 10, 0.7, a.seed + 11, X + 400, -2100), 0.35, 0.6, x=X + 600, y=-2100)
    mud = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", low, mud_n, x=X + 800, y=-2000), a.mud, x=X + 1000, y=-2000)
    nsep = node(nt, "ShaderNodeSeparateXYZ", X + 200, -2300)
    link(nt, geo.outputs["Normal"], nsep.inputs[0])
    up = map_range(nt, nsep.outputs["Z"], 0.55, 0.95, x=X + 400, y=-2300)
    dust = math_node(nt, "MULTIPLY", up, map_range(nt, noise(nt, obj, 9, 6, 0.6, a.seed + 13, X + 400, -2500),
                                                   0.3, 0.75, x=X + 600, y=-2500), x=X + 800, y=-2400)
    # rust skips near-black texels (rubber, black plastic)
    hsv = node(nt, "ShaderNodeSeparateColor", X + 200, 0, mode="HSV")
    link(nt, base, hsv.inputs[0])
    rustable = map_range(nt, hsv.outputs[2], 0.05, 0.14, x=X + 400, y=0)
    rust = math_node(nt, "MAXIMUM", math_node(nt, "MAXIMUM", blobs, chips, x=X + 1000, y=-900),
                     math_node(nt, "MULTIPLY", cavity, speck, x=X + 1000, y=-1100), x=X + 1200, y=-1000)
    rust = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", rust, rustable, x=X + 1400, y=-1000), rust_k,
                     x=X + 1600, y=-1000)

    # ---- colours
    faded = node(nt, "ShaderNodeHueSaturation", X + 600, 200)
    link(nt, base, faded.inputs["Color"])
    faded.inputs["Saturation"].default_value = 0.72
    faded.inputs["Value"].default_value = 0.62
    grime = map_range(nt, noise(nt, obj, 5, 10, 0.65, a.seed + 17, X + 600, 0), 0.3, 0.7, 0.62, 1.0, x=X + 800, y=0)
    paint = mix_rgb(nt, 1.0, faded.outputs[0], (1, 1, 1, 1), "MULTIPLY", X + 1000, 200)
    link(nt, grime, paint.node.inputs[7])
    paint = mix_rgb(nt, 0.35, paint, (0.55, 0.42, 0.3, 1), "MULTIPLY", X + 1100, 250)  # a brown film of old dirt
    # chrome without its shine reads as dull grey steel in the game
    steel_k = metal if metal is not None else metal_k
    steel = mix_rgb(nt, 0.6, paint, (0.36, 0.35, 0.33, 1), "MIX", X + 1200, 300)
    paint = mix_rgb(nt, steel_k, paint, steel, "MIX", X + 1400, 200)
    # dirt in the cavities
    paint = mix_rgb(nt, math_node(nt, "MULTIPLY", cavity, 0.7, x=X + 1400, y=0), paint, (0.08, 0.065, 0.05, 1), "MIX",
                    X + 1600, 200)
    if rust_img:
        mp = node(nt, "ShaderNodeMapping", X + 600, -300)
        link(nt, obj, mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (1.7, 1.7, 1.7)
        rt = node(nt, "ShaderNodeTexImage", X + 800, -300, image=rust_img, projection="BOX", projection_blend=0.25)
        link(nt, mp.outputs[0], rt.inputs["Vector"])
        rust_col = mix_rgb(nt, 0.6, rt.outputs["Color"], (0.42, 0.17, 0.06, 1), "MULTIPLY", X + 1000, -300)
        dark = mix_rgb(nt, 1.0, rust_col, (0.45, 0.4, 0.38, 1), "MULTIPLY", X + 1100, -400)
        rust_col = mix_rgb(nt, map_range(nt, noise(nt, obj, 11, 6, 0.6, a.seed + 21, X + 800, -500), 0.4, 0.65,
                                         x=X + 1000, y=-500), rust_col, dark, "MIX", X + 1200, -350)
    else:
        rust_col = mix_rgb(nt, blobs, (0.32, 0.13, 0.05, 1), (0.16, 0.06, 0.03, 1), "MIX", X + 1000, -300)
    col = mix_rgb(nt, rust, paint, rust_col, "MIX", X + 1800, 200)
    col = mix_rgb(nt, mud, col, (0.17, 0.13, 0.085, 1), "MIX", X + 2000, 200)
    col = mix_rgb(nt, math_node(nt, "MULTIPLY", dust, 0.25, x=X + 2000, y=0), col, (0.36, 0.33, 0.28, 1), "MIX",
                  X + 2200, 200)
    link(nt, col, bsdf.inputs["Base Color"])

    dirty = math_node(nt, "MAXIMUM", rust, mud, x=X + 1800, y=-200)
    clean = math_node(nt, "SUBTRACT", 1.0, dirty, x=X + 2000, y=-200)
    if met_src:
        link(nt, math_node(nt, "MULTIPLY", met_src, clean, x=X + 2200, y=-300), bsdf.inputs["Metallic"])
    else:
        link(nt, math_node(nt, "MULTIPLY", met_val, clean, x=X + 2200, y=-300), bsdf.inputs["Metallic"])
    r0 = rgh_src if rgh_src else rgh_val
    r1 = math_node(nt, "MAXIMUM", r0, 0.45, x=X + 2200, y=-450)
    rgh = math_node(nt, "ADD", math_node(nt, "MULTIPLY", r1, clean, x=X + 2400, y=-450),
                    math_node(nt, "MULTIPLY", dirty, 0.92, x=X + 2400, y=-600), x=X + 2600, y=-500)
    link(nt, rgh, bsdf.inputs["Roughness"])
    return True


def base_image(mat):
    bsdf = find(mat.node_tree, "ShaderNodeBsdfPrincipled") if mat and mat.node_tree else None
    if not bsdf or not bsdf.inputs["Base Color"].is_linked:
        return None
    n = bsdf.inputs["Base Color"].links[0].from_node
    return n.image if n.bl_idname == "ShaderNodeTexImage" else None


def scene_box(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def setup_render(box, eevee=True):
    sc = bpy.context.scene
    if eevee:
        for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                sc.render.engine = eng
                break
            except TypeError:
                pass
    else:
        sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 960
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w") if not sc.world else sc.world
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = find(w.node_tree, "ShaderNodeBackground")
    bg.inputs[0].default_value = (0.32, 0.33, 0.35, 1)
    bg.inputs[1].default_value = 0.9
    c = (box[0] + box[1]) / 2
    r = (box[1] - box[0]).length / 2
    cam = bpy.data.objects.get("pm_cam")
    if not cam:
        cam = bpy.data.objects.new("pm_cam", bpy.data.cameras.new("pm_cam"))
        sc.collection.objects.link(cam)
        sun = bpy.data.objects.new("pm_sun", bpy.data.lights.new("pm_sun", "SUN"))
        sun.data.energy = 3.5
        sun.data.angle = math.radians(8)
        sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
        sc.collection.objects.link(sun)
    cam.data.lens = 50
    d = r / math.tan(cam.data.angle / 2) * 1.05
    yaw, pitch = math.radians(-40), math.radians(16)  # glTF imports +y up as Blender +z; front is -y for most models
    cam.location = c + Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * d
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    a = args()
    out = Path(a.out)
    (out / "textures").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.inp)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    box = scene_box(meshes)
    if a.length > 0:
        k = a.length / max(box[1] - box[0])
        for o in bpy.context.scene.objects:
            if o.parent is None:
                o.scale *= k
                o.location *= k
        bpy.context.view_layer.update()
        box = scene_box(meshes)
    print("WEATHER %d meshes, box %s .. %s" % (len(meshes), tuple(box[0]), tuple(box[1])))
    setup_render(box)
    render(out / "before.png")

    rust_img = bpy.data.images.load(str(RUST_TEX)) if RUST_TEX.exists() else None
    mats = {m for o in meshes for m in o.data.materials if m and m.node_tree}
    originals = {m.name: base_image(m) for m in mats}
    for m in mats:
        weather_material(m, box, rust_img, a)
    if a.preview_only:
        render(out / "after_shaded.png")
        return

    # ---- bake the weathered colour (Cycles, colour only - no light in it)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.device = "CPU"
    targets = {}
    for m in mats:
        src = originals[m.name]
        res = min(a.res, max(src.size)) if src and max(src.size) > 0 else 512
        img = bpy.data.images.new(re.sub(r"[^\w]+", "_", m.name) + "_old", res, res)
        t = node(m.node_tree, "ShaderNodeTexImage", 400, 600, image=img)
        m.node_tree.nodes.active = t
        targets[m.name] = img
    for o in meshes:
        if not o.data.uv_layers:
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project()
            bpy.ops.object.mode_set(mode="OBJECT")
        for s in bpy.context.selected_objects:
            s.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=8, use_clear=False)
        print("WEATHER baked", o.name)
    for name, img in targets.items():
        p = out / "textures" / (img.name + ".png")
        img.filepath_raw = str(p)
        img.file_format = "PNG"
        img.save()

    # ---- the game's view: the baked colour only, matte
    for m in mats:
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.bl_idname not in ("ShaderNodeOutputMaterial",):
                nt.nodes.remove(n)
        bsdf = node(nt, "ShaderNodeBsdfPrincipled", 0, 0)
        bsdf.inputs["Roughness"].default_value = 0.85
        bsdf.inputs["Metallic"].default_value = 0.0
        t = node(nt, "ShaderNodeTexImage", -400, 0, image=targets[m.name])
        link(nt, t.outputs["Color"], bsdf.inputs["Base Color"])
        link(nt, bsdf.outputs[0], find(nt, "ShaderNodeOutputMaterial").inputs["Surface"])
    setup_render(box)
    render(out / "after.png")

    if a.tris:
        total = sum(len(o.data.polygons) for o in meshes)  # glTF meshes are triangles
        ratio = min(1.0, a.tris / max(1, total))
        for o in meshes:
            d = o.modifiers.new("dec", "DECIMATE")
            d.ratio = ratio
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier="dec")
        print("WEATHER decimated %d -> %d tris" % (total, sum(len(o.data.polygons) for o in meshes)))
    bpy.ops.export_scene.gltf(filepath=str(out / "weathered.glb"), export_format="GLB")
    print("WEATHER done", out)


main()
