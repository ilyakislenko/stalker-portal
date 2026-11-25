"""portal-mod engine patch E52: a vehicle's dashboard readings for the scripts (user, 2026-11-24: «интерфейсов всяких
все-таки не хватает, а то ты просто едешь, у тебя экран пустой и все»).

The engine's own car panel (ui\\car_panel.xml) is a health bar only - its speedometer and tachometer are commented out
in UICarPanel.cpp. Lua could already read a car's velocity, health, fuel, lights and ignition (CarScript.cpp), not its
engine: scripts/pm_car_hud.script draws a dashboard and needs these too. New CCar members, bound in CarScript.cpp:
  PmRpm()       engine speed, rev/min (the engine keeps rad/s)
  PmMaxRpm()    max_engine_rpm of the car definition, rev/min
  PmGear()      the gearbox's gear: 0 reverse, 1.. forward
  PmGears()     forward gears in [transmission_gear_ratio]
  PmDrive()     1 while the engine pulls (ignition on, clutch in, gear engaged); off the gas the engine's car is
                declutched and coasting (CCar::ReleaseForward)
  PmHandBrake() 1 while the hand brake key is held
xrGame/Car.h (inline getters by GetFuel) and CarScript.cpp.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E52"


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


H_GETTERS = """    // portal-mod E52: the dashboard's readings for the scripts (CarScript.cpp; scripts\\pm_car_hud.script)
    float PmRpm() { return m_current_rpm * 60.f / (2.f * M_PI); } // rev/min (kept in rad/s)
    float PmMaxRpm() { return m_max_rpm * 60.f / (2.f * M_PI); }
    int PmGear() { return int(m_current_transmission_num); } // 0 reverse, 1.. forward
    int PmGears() { return int(m_gear_ratious.size()) - 1; } // forward gears
    int PmDrive() { return (b_engine_on && b_clutch && e_state_drive == drive) ? 1 : 0; } // the engine pulls
    int PmHandBrake() { return brp ? 1 : 0; }
"""

SCRIPT_DEFS = """                  .def("SwitchLights", &CCar::SwitchLights)
                  // portal-mod E52: the dashboard's readings
                  .def("PmRpm", &CCar::PmRpm)
                  .def("PmMaxRpm", &CCar::PmMaxRpm)
                  .def("PmGear", &CCar::PmGear)
                  .def("PmGears", &CCar::PmGears)
                  .def("PmDrive", &CCar::PmDrive)
                  .def("PmHandBrake", &CCar::PmHandBrake)
"""


def main():
    patch("xrGame/Car.h", [("    float GetFuelTank() { return m_fuel_tank; }\n", "after", H_GETTERS)])
    patch("xrGame/CarScript.cpp", [('                  .def("SwitchLights", &CCar::SwitchLights)\n', "replace", SCRIPT_DEFS)])


if __name__ == "__main__":
    main()
