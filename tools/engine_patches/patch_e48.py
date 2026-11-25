"""portal-mod engine patch E48: the scene camera (E21) with a roll - the drone flown like a real one (2026-11-24).

User: «Важно, чтобы он мог летать на все 360 градусов, там, вверх ногами, по воздуху и прочими способами, прям как
настоящий дрон 1 в 1». The drone flown by hand (pm_drone.script) is now an acro quadcopter: thrust along its own up,
the mouse rolls and pitches it with no limit (flips, rolls, upside down). Its camera is on its body, so the main view
must roll with it - but E21's CPortalCineCam always set the camera's up to the world's (0, 1, 0).
Now:
  - level.cine_cam_up(p, d, up, fov): the same scene camera with its up vector (made square to d here; the camera
    manager squares it again after the effectors); level.cine_cam(p, d, fov) keeps the level camera (up cleared);
  - the view's roll goes everywhere the camera's top does (the view matrix, Device.vCameraTop, the sound listener).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E48"


def patch(rel, edits):
    p = ENG / rel
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    s = raw.decode("utf-8-sig")
    if MARK in s:
        print("skip (already patched)", rel)
        return
    nl = "\r\n" if "\r\n" in s else "\n"
    for anchor, how, text in edits:
        anchor, text = anchor.replace("\n", nl), text.replace("\n", nl)
        n = s.count(anchor)
        if n != 1:
            raise SystemExit(f"{rel}: anchor found {n} times: {anchor!r}")
        i = s.index(anchor)
        if how == "replace":
            s = s[:i] + text + s[i + len(anchor):]
        else:
            at = i + len(anchor) if how == "after" else i
            s = s[:at] + text + s[at:]
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
    print("patched", rel)


patch("xrGame/level_script.cpp", [
    ("""static Fvector pm_cine_p{}, pm_cine_d{0.f, 0.f, 1.f};
static float pm_cine_fov{};
""", "after", """static Fvector pm_cine_n{}; // portal-mod E48: the camera's up (zero: level, the world's up)
"""),
    ("""        info.n.set(0.f, 1.f, 0.f);
        if (_abs(pm_cine_d.y) > 0.99f)
            info.n.set(0.f, 0.f, 1.f);
""", "after", """        if (pm_cine_n.square_magnitude() > EPS) // portal-mod E48: a rolled camera (the drone flown upside down)
        {
            Fvector n = pm_cine_n;
            n.mad(pm_cine_d, -n.dotproduct(pm_cine_d));
            if (n.square_magnitude() > EPS)
                info.n.set(n.normalize());
        }
"""),
    ("""    pm_cine_fov = fov;
    portal_mod::cine = true;
""", "after", """    pm_cine_n.set(0.f, 0.f, 0.f); // portal-mod E48: level unless cine_cam_up gives the up
"""),
    ("""static void cine_cam_off() { portal_mod::cine = false; }
""", "before", """// portal-mod E48: the scene camera with its up vector (its roll)
static void cine_cam_up(Fvector p, Fvector d, Fvector n, float fov)
{
    cine_cam(p, d, fov);
    pm_cine_n = n;
}
"""),
    ("""            def("cine_cam", &cine_cam), def("cine_cam_off", &cine_cam_off), def("cine_cam_on", &cine_cam_on), // portal-mod E21
""", "after", """            def("cine_cam_up", &cine_cam_up), // portal-mod E48
"""),
])
