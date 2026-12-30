#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Write docs/simulations/data/channel_screen.csv and dc_drop.csv from the kisi reports of both carriers.

  kisi check hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb --all --max 999 > /tmp/kisi/check_Base.json
  kisi power hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb > /tmp/kisi/power_Base.json
  (the same for Mezz)
  python3 docs/calc/kisi_tables.py /tmp/kisi
"""
import csv
import json
import pathlib
import sys

DATA = pathlib.Path(__file__).resolve().parents[1] / "simulations" / "data"


def num(x, digits=2):
    return "" if x is None else round(x, digits)


def main() -> None:
    src = pathlib.Path(sys.argv[1])
    with open(DATA / "channel_screen.csv", "w", newline="", encoding="utf-8") as f, open(DATA / "dc_drop.csv", "w", newline="", encoding="utf-8") as g:
        screen, power = csv.writer(f, lineterminator="\n"), csv.writer(g, lineterminator="\n")
        screen.writerow("board net net_class rate_gbps length_mm vias z_mean_ohm il_nyquist_db return_loss_db skew_ps stub_ghz eye_height eye_width_ui status criteria_not_green".split())
        power.writerow("board rail voltage_v load_a max_drop_mv drop_percent copper_loss_mw via_count vias_over_capacity".split())
        for board, side in (("PCB-A", "Base"), ("PCB-B", "Mezz")):
            check = json.loads((src / f"check_{side}.json").read_text(encoding="utf-8"))
            if check["rows_omitted"]:
                sys.exit(f"{side}: {check['rows_omitted']} rows missing, repeat kisi check with a larger --max")
            for r in sorted(check["rows"], key=lambda r: r["net"]):
                m = r["metrics"]
                screen.writerow([board, r["net"], r["class"], r["rate_gbps"], num(r["length_mm"]), r["vias"], num(m["z_mean"]), num(m["il_nyq_db"]), num(m["rl_db"]),
                                 num(m["skew_ps"], 3), num(m["stub_ghz"], 1), num(m["eye_h"], 4), num(m["eye_w_ui"], 3), r["status"],
                                 " ".join(c["key"] for c in r["criteria"] if c["status"] != "green")])
            for r in sorted(json.loads((src / f"power_{side}.json").read_text(encoding="utf-8"))["rails"], key=lambda r: r["rail"]):
                v, drop = r.get("voltage"), r.get("max_drop_mv")
                power.writerow([board, r["rail"], v, num(r.get("load_a"), 3), num(drop), num(drop / v / 10, 3) if v and drop is not None else "", num(r.get("copper_loss_mw"), 1),
                                r["vias"]["count"], r["vias"]["over_capacity"]])


if __name__ == "__main__":
    main()
