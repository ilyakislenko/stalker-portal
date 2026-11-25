# Blender side of tools/t800_head.py: the T-800 model's head meshes out to numpy (model units, the FBX's own axes after
# import: Blender Z up), with the eye and head bones and the whole model's bounds.
# Usage: E:\blender\blender.exe -b -P tools/t800_export.py -- <model.fbx> <out.npz>
import sys
import bpy
import bmesh
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
FBX, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
arm = bpy.data.objects["Reference"]
bpy.context.view_layer.update()
data = {}
lo, hi = np.full(3, 1e9), np.full(3, -1e9)
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.calc_loop_triangles() if hasattr(me, "calc_loop_triangles") else None
    mw = np.array(o.matrix_world)
    P = np.array([mw @ np.array([*v.co, 1.0]) for v in me.vertices])[:, :3]
    lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
    uvl = me.uv_layers.active.data if me.uv_layers.active else None
    tris, uvs, nrm, mat = [], [], [], []
    rot = mw[:3, :3]
    for poly in me.polygons:
        loops = list(poly.loop_indices)
        tris.append([me.loops[li].vertex_index for li in loops])
        uvs.append([tuple(uvl[li].uv) if uvl else (0, 0) for li in loops])
        nrm.append([tuple(rot @ np.array(me.loops[li].normal)) for li in loops] if hasattr(me.loops[loops[0]], "normal") else [tuple(rot @ np.array(poly.normal))] * 3)
        mat.append(poly.material_index)
    names = [m.name if m else "" for m in o.data.materials]
    tex = []
    for m in o.data.materials:
        t = ""
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    t = n.image.filepath
                    break
        tex.append(t)
    data[o.name + "/P"] = P
    data[o.name + "/T"] = np.array(tris, dtype=np.int32)
    data[o.name + "/UV"] = np.array(uvs, dtype=np.float32)
    data[o.name + "/N"] = np.array(nrm, dtype=np.float32)
    data[o.name + "/M"] = np.array(mat, dtype=np.int32)
    data[o.name + "/mats"] = np.array(names + ["|"] + tex)
    print("MESH", o.name, len(P), "verts", len(tris), "tris", names, tex, "box", P.min(0).round(2), P.max(0).round(2))
    o.evaluated_get(dg).to_mesh_clear()
data["box"] = np.array([lo, hi])
for b in arm.data.bones:
    if any(k in b.name.lower() for k in ("eye", "head", "neck", "jaw")):
        data["bone/" + b.name] = np.array(arm.matrix_world @ b.head_local)
        print("BONE", b.name, tuple(round(x, 3) for x in arm.matrix_world @ b.head_local))
print("BOX", lo.round(2), hi.round(2))
np.savez(OUT, **data)
