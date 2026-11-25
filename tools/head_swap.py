"""One character's head on another's body: the body model's head child (its face/head mesh) replaced by the donor's,
both skinned to the same stalker skeleton, so the result animates, talks and holds weapons as the body model did.
For the Wolf gag: Wolf stripped to a rookie's jacket keeps his own face (green_stalker_8's head is another man's).

  python tools/head_swap.py <body.ogf> <donor.ogf> <out.ogf>
  python tools/head_swap.py _gen/ogf_src/meshes/actors/novice/green_stalker_8.ogf \
      _gen/ogf_src/meshes/actors/neytral/stalker_neytral_balon_1.ogf _gen/gamedata/meshes/actors/portal_mod/wolf_novice.ogf
  in:  character visuals unpacked from the game (tools/xrdb_unpack.py --only meshes\\actors\\...)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ogf_dump import chunks  # noqa: E402
from t800_head import bones_and_bind, read_child, with_children  # noqa: E402


def head_index(kids):
    """The head child: textured act_*face* or act_*head*."""
    for i, c in enumerate(kids):
        t = c["tex"].lower()
        if "face" in t or "head" in t:
            return i
    return None


def main():
    body_p, donor_p, out_p = (Path(a) for a in sys.argv[1:4])
    body, donor = body_p.read_bytes(), donor_p.read_bytes()
    nb, nd = bones_and_bind(body)[0], bones_and_bind(donor)[0]
    if nb != nd:
        sys.exit("the skeletons differ: %d vs %d bones" % (len(nb), len(nd)))
    raw_b = [sub for cid, data in chunks(body) if cid == 9 for _, sub in chunks(data)]
    raw_d = [sub for cid, data in chunks(donor) if cid == 9 for _, sub in chunks(data)]
    kb, kd = [read_child(s) for s in raw_b], [read_child(s) for s in raw_d]
    ib, idn = head_index(kb), head_index(kd)
    if ib is None or idn is None:
        sys.exit("no head child (body %s, donor %s)" % (ib, idn))
    raw_b[ib] = raw_d[idn]
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_bytes(with_children(body, raw_b))
    print("%s: head %s -> %s (%d verts) -> %s" % (body_p.name, kb[ib]["tex"], kd[idn]["tex"], len(kd[idn]["v"]), out_p))


if __name__ == "__main__":
    main()
