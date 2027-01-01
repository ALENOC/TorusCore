#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Parts list of the TorusCore-A4 card, made from the board files (needs the Python module of KiCad 10).

  python3 hardware/scripts/build_bom.py          # writes the CSV file and the parts of docs/bom_carrier_a4.md
  python3 hardware/scripts/build_bom.py --check   # writes nothing, stops with an error if a file is not up to date

Quantities and references come from the boards. Part numbers and prices are in the tables below.
A part on a board without a line here, or a line without a part, stops the script.
"""
import collections
import csv
import io
import pathlib
import re
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[2]
CSV = ROOT / "hardware" / "bom_toruscore_a4_rev1_8.csv"
DOC = ROOT / "docs" / "bom_carrier_a4.md"
BOARDS = {"A": "TorusCore_A4_Base", "B": "TorusCore_A4_Mezz", "Bridge": "TorusBridge_A4"}
NOT_A_PART = re.compile(r"(TestPoint_|MountingHole_|PCIe_CEM_|Edge_)")
L, J, D, E = "LCSC", "JLCPCB", "DigiKey", "estimate"

# value on the board, start of the footprint name: section, maker, part number, price in USD, source, stock, note
P = {
    # main chips
    ("PI7C9X3G808GPCHFCEX", "Diodes_HFCBGA"): ("Chips", "Diodes", "PI7C9X3G808GPCHFCEX", 56.04, D, "340", "PCIe switch. 45.91 USD from 10 pieces. New stock takes 40 weeks. No second source"),
    ("STM32G030C8T6", ""): ("Chips", "ST", "STM32G030C8T6", 1.73, L, "5,781", "Controller"),
    ("PI6CB33802ZLIEX", ""): ("Chips", "Diodes", "PI6CB33802ZLIEX", 4.21, D, "24,000", "Clock buffer, 8 outputs, 85 Ohm, 48-TQFN 6 x 6 mm. Price from 10 pieces"),
    ("PI6CB33402ZHIEX", ""): ("Chips", "Diodes", "PI6CB33402ZHIEX", 3.80, D, "4,090", "Clock buffer of the two SSDs of PCB-A, 4 outputs, 85 Ohm. Not PI6CB33401 (100 Ohm)"),
    ("LMK6HA10000ADLER", ""): ("Chips", "TI", "LMK6HA10000ADLER", 5.55, D, "1,508", "100 MHz oscillator, HCSL, 3.3 V, 3.2 x 2.5 mm. 4.25 USD from 10 pieces. Alternates on the same pads: Abracon AX3HAF1-100.0000T (380 at JLCPCB, 5.59 USD), SiTime SIT9375AI-04B2-3310-100.000000"),
    ("DS110DF111SQ/NOPB", ""): ("Chips", "TI", "DS110DF111SQ/NOPB", 17.10, L, "161", "Retimer of SFP+ port 1. 24.50 USD at DigiKey (2,521 in stock)"),
    ("ECS-2520MV-250-CN-TR", ""): ("Chips", "ECS", "ECS-2520MV-250-CN-TR", 1.59, L, "1,228", "25 MHz oscillator of the retimer. Alternate with the same pins: YXC OT252025MJBA4SL, 0.64 USD, 8,138 in stock"),
    ("TMUXHS4212RKSR", ""): ("Chips", "TI", "TMUXHS4212RKSR", 0.95, L, "12,479", "10 Gb/s switch between SFP+ and SSD"),
    ("SGM7227YMS10G/TR", ""): ("Chips", "SG Micro", "SGM7227YMS10G/TR", 0.61, L, "3,462", "USB 2.0 switch"),
    ("74CBTLV3253PW", ""): ("Chips", "Nexperia", "74CBTLV3253PW,118", 0.45, L, "11,295", "UART switch"),
    ("PCA9543APW", ""): ("Chips", "TI or NXP", "PCA9543APW", 1.65, L, "84 + 27", "I2C switch"),
    ("PCA9535PW", ""): ("Chips", "NXP", "PCA9535PW,118", 1.22, L, "5,436", "SFP+ status and control pins"),
    ("PCA9306DC", ""): ("Chips", "TI", "PCA9306DCUR", 0.72, L, "24,936", "I2C level shifter. Compare the pin table before using another suffix"),
    ("LM75BD", ""): ("Chips", "NXP or compatible", "LM75BD", 0.36, L, "5,147", "Temperature of the exhaust air"),
    ("74LVC2G07GW", ""): ("Chips", "Nexperia or compatible", "74LVC2G07GW", 0.06, L, "4,089", "Reset and slot signals"),
    # power
    ("TPS548B28RWWR", ""): ("Power", "TI", "TPS548B28RWWR", 1.59, L, "19,435", "5 V converter, 20 A, one for each module"),
    ("1.2uH_SRP1038A", ""): ("Power", "Bourns", "SRP1038A-1R2M", 1.10, E, "", "Inductor of the 5 V converters. Irms 17 A, Isat 33 A, 10 x 10 x 3.8 mm"),
    ("0.47uH_SRP7028A", ""): ("Power", "Bourns", "SRP7028A-R47M", 2.03, L, "89", "Input filter. Irms 17.5 A, Isat 26 A. Checked alternate: SRP7028AA-R47M, about 0.80 USD, same pads, Isat 20 A, needed 7 A"),
    ("2.2uH_SRP7028A", ""): ("Power", "Bourns", "SRP7028A-2R2M", 0.56, L, "625", "Inductor of the 3.3 V converters and of the fan supply"),
    ("1.0uH_SRP7028A", ""): ("Power", "Bourns", "SRP7028A-1R0M", 0.79, L, "754", "Inductor of the 0.95 V converter of the PCIe switch"),
    ("4.7uH_3015", ""): ("Power", "Changjiang", "FNR3015S4R7MT", 0.04, L, "73,325", "Inductor of the SFP+ supply filters and of the 3.3 V converter of the PCIe switch"),
    ("SY8388ARHC", ""): ("Power", "Silergy", "SY8388ARHC", 0.52, L, "2,088", "3.3 V on both boards and 0.95 V of the switch, 8 A"),
    ("SY8303AIC", ""): ("Power", "Silergy", "SY8303AIC", 0.70, L, "77,290", "3.3 V supply of the switch"),
    ("AP7361C-18Y5-13", ""): ("Power", "Diodes", "AP7361C-18Y5-13", 0.34, E, "", "1.8 V of the switch, SOT-89-5"),
    ("TPS259850RQPR", ""): ("Power", "TI", "TPS259850RQPR", 6.92, D, "2,618", "12 V main fuse chip, 60 A. Price from 10 pieces"),
    ("TCKE812NA", ""): ("Power", "Toshiba", "TCKE812NA,RF", 0.90, L, "5,307", "Fuse chip of the slot 12 V and of the fans"),
    ("0453010.MR_10A", ""): ("Power", "Littelfuse", "0453010.MR", 0.25, L, "2,380", "10 A fuse of each module"),
    ("SMDJ12A", ""): ("Power", "Littelfuse", "SMDJ12A", 0.61, L, "2,235", "12 V input clamp"),
    ("SMDJ14A", ""): ("Power", "any", "SMDJ14A", 0.28, L, "2,962", "Fan supply clamp"),
    ("SMDJ6.0A", ""): ("Power", "any", "SMDJ6.0A", 0.29, L, "5,805", "5 V clamp of each module"),
    ("SMAJ3.5A", ""): ("Power", "any", "SMAJ3.5A", 0.10, E, "", "3.3 V clamp"),
    ("SS34", ""): ("Power", "any", "SS34", 0.04, L, "380,471", "Schottky diode in SMA, surge current above 50 A (LCSC C908680: 80 A)"),
    ("PESD15VL2BT", ""): ("Power", "Nexperia", "PESD15VL2BT,215", 0.15, L, "79,359", "Fan connector protection"),
    ("RClamp0524P", ""): ("Power", "Semtech or compatible", "RCLAMP0524PATCT", 0.06, L, "156,058", "USB-C protection"),
    ("BSS138", ""): ("Power", "any", "BSS138", 0.03, L, "497,905", "Small transistor for fans, lights and the cooling interlock"),
    # connectors
    ("A256S_LPCAMM2_644P", ""): ("Connectors", "TE", "2513069-1", 22.50, E, "", "Module connector. HOLD: do not buy before Axera confirms the part (AX-5)"),
    ("1-2199230-6", ""): ("Connectors", "TE", "1-2199230-6", 2.00, L, "2,119", "M.2 socket, key M"),
    ("219116-0161", ""): ("Connectors", "Molex", "219116-0161", 2.46, J, "95", "12V-2x6 input. 2191161161 (22 at LCSC, 379 at element14) has the same body and the same holes"),
    ("212528-0600", ""): ("Connectors", "Molex", "212528-0600", 1.50, J, "700", "12 V between the boards, Micro-Fit+ 2 x 3, right angle"),
    ("USB4105-GF-A", ""): ("Connectors", "GCT", "USB4105-GF-A", 1.02, L, "749", "USB-C"),
    ("47053-1000", ""): ("Connectors", "Molex", "470531000", 0.20, L, "35,481", "Fan connector"),
    ("HDR_1x04_SWD", ""): ("Connectors", "any", "pin header 1 x 4, 2.54 mm", 0.05, E, "", "Controller programming"),
    ("HDR_1x06_JTAG", ""): ("Connectors", "any", "pin header 1 x 6, 2.54 mm", 0.05, E, "", "Switch test"),
    ("DLW21SN900SQ2L", ""): ("Connectors", "Murata", "DLW21SN900SQ2L", 0.13, L, "43,925", "USB-C filter"),
    # capacitors
    ("330uF_6V3_9mR", ""): ("Bulk", "Panasonic", "6TPF330M9L", 1.886, J, "5,120", "330 uF, 6.3 V, 9 mOhm, 7.3 x 4.3 x 2.8 mm. Price from 10 pieces, five for each module (D-62)"),
    ("220uF_25V", "CP_Elec_8x10.5"): ("Capacitors", "any", "220 uF 25 V, hybrid aluminium", 0.32, L, "3,416", "ESR 20 to 35 mOhm, 8 x 10.5 mm"),
    ("100uF_25V", "CP_Elec_6.3x7.7"): ("Capacitors", "any", "PM101M025E077PTR", 0.22, L, "8,442", ""),
    ("47uF_10V_0805", ""): ("Capacitors", "any", "CGA0805X5R476M100MT", 0.175, L, "169,573", "X5R"),
    ("22uF_25V_0805", ""): ("Capacitors", "Samsung", "CL21A226MAYNNNE", 0.157, L, "585,180", "X5R 25 V"),
    ("22uF_10V_0805", ""): "22uF_25V_0805",
    ("22uF_0805", ""): "22uF_25V_0805",
    ("10uF_25V_0805", ""): ("Capacitors", "Samsung", "CL21A106KAYNNNE", 0.069, L, "8,957,356", "X5R 25 V"),
    ("10uF_0805", ""): "10uF_25V_0805",
    ("2.2uF_25V_0805", ""): ("Capacitors", "Samsung", "CL21B225KAFNNNE", 0.033, L, "442,566", "X7R 25 V"),
    ("22uF_6.3V_0603", ""): ("Capacitors", "Samsung", "CL10A226MQ8NRNC", 0.031, L, "3,436,700", "X5R 6.3 V"),
    ("10uF_25V_0603", ""): ("Capacitors", "Samsung", "CL10A106MA8NRNC", 0.048, L, "5,771,833", "X5R 25 V"),
    ("1uF_25V_0603", ""): ("Capacitors", "Samsung", "CL10B105KA8NNNC", 0.023, L, "3,239,556", "X7R 25 V"),
    ("10uF_6.3V_0402", ""): ("Capacitors", "Murata", "GRM155R60J106ME44D", 0.021, L, "1,393,980", "X5R 6.3 V"),
    ("4.7uF_0402", ""): ("Capacitors", "Samsung", "CL05A475KP5NRNC", 0.015, L, "1,091,958", "X5R 10 V"),
    ("2.2uF_10V_0402", ""): ("Capacitors", "Samsung", "CL05A225KP5NSNC", 0.013, L, "592,485", "X5R 10 V"),
    ("2.2uF_0402", ""): "2.2uF_10V_0402",
    ("1uF_25V_0402", ""): ("Capacitors", "Samsung", "CL05A105KA5NQNC", 0.008, L, "12,350,972", "X5R 25 V"),
    ("1uF_0402", ""): "1uF_25V_0402",
    ("100nF_50V_0402", ""): ("Capacitors", "Samsung", "CL05B104KB54PNC", 0.010, L, "23,846,857", "X7R 50 V"),
    ("100nF_25V_0402", ""): ("Capacitors", "Yageo", "CC0402KRX7R8BB104", 0.007, L, "2,266,581", "X7R 25 V"),
    ("100nF_0402", ""): ("Capacitors", "Samsung", "CL05B104KO5NNNC", 0.004, L, "38,462,542", "X7R 16 V"),
    ("100nF", "C_0402"): "100nF_0402",
    ("22nF_0402", ""): ("Capacitors", "Yageo", "CC0402KRX7R9BB223", 0.006, L, "801,882", "X7R 50 V"),
    ("10nF_0402", ""): ("Capacitors", "Samsung", "CL05B103KB5NNNC", 0.004, L, "4,160,040", "X7R 50 V"),
    ("1nF_0402", ""): ("Capacitors", "Yageo", "CC0402KRX7R9BB102", 0.002, L, "8,315,188", "X7R 50 V"),
    ("100pF_0402", ""): ("Capacitors", "any", "100 pF 50 V C0G 0402", 0.002, E, "", ""),
    ("220nF", "C_0201"): ("Capacitors", "Murata", "GRM033R61E224KE01D", 0.011, L, "141,145", "X5R 25 V, 10 %. In the fast lanes and at the retimer"),
    ("220nF_0201", ""): "220nF",
    ("100nF_0201", ""): ("Capacitors", "Murata", "GRM033R61E104KE14D", 0.012, L, "2,939,971", "X5R 25 V"),
    ("22nF_0201", ""): ("Capacitors", "Taiyo Yuden", "EMK063B7223KP-F", 0.006, L, "747", "X7R 16 V, loop filter of the retimer"),
    # resistors and small parts
    ("10k_NTC_0402", ""): ("Resistors", "Murata", "NCP15XH103F03RC", 0.017, J, "1,454,592", "10 kOhm NTC, 1 %. The firmware uses its table (B = 3434 K)"),
    ("FB_600R_0603", ""): ("Resistors", "Murata", "BLM18KG601SN1D", 0.018, L, "1,272,069", "Ferrite bead"),
    ("BLU_0603", ""): ("Resistors", "any", "LED blue 0603", 0.01, E, "", ""),
    ("GRN_0603", ""): ("Resistors", "any", "LED green 0603", 0.01, E, "", ""),
    ("RED_0603", ""): ("Resistors", "any", "LED red 0603", 0.01, E, "", ""),
}
# parts that are needed but are not on a board file: section, number, name, maker, part number, price, source, stock, note
EXTRA = [
    ("Boards", 1, "PCB_A, PCB_B", "JLCPCB", "8 layers, JLC08161H-3313, NP-175F", 76.46, "quote 2026-12-29", "", "Set of the two bare boards. Five sets cost 382.28 USD, without shipping and tax"),
    ("Chips", 1, "HS_SW", "any", "heatsink 15 x 15 x 10 mm", 0.80, E, "", "On the PCIe switch"),
    ("Connectors", 1, "J_SFP01 cage", "UMAX", "UMAX7212401", 2.34, J, "337", "SFP+ cage 1 x 2, press-fit. Alternates in the same holes: TE 2007263-1 (327 at DigiKey), TE 2007263-3, Molex 74754-0210"),
    ("Connectors", 2, "J_SFP01 connector", "TE", "1888247-1", 0.72, L, "7,560", "SFP+ connector"),
    ("Connectors", 4, "M.2 standoff", "Wurth", "9774025243R", 1.31, D, "", "M2 nut for each SSD"),
    ("Connectors", 1, "J_PWR_INT harness", "any", "6 wires 16 AWG, 65 mm", 3.00, E, "", "Two Molex housings 206461-0600 (0.64 USD) and twelve terminals 206460-0041 (0.09 USD)"),
    ("Connectors", 1, "J_USBC gasket", "any", "conductive gasket", 0.50, E, "", "Between USB-C shell and bracket"),
]
SPLIT = {"UMAX7212401+2x1888247-1"}      # one footprint, listed as two parts in EXTRA
SECTIONS = ["Boards", "Chips", "Power", "Connectors", "Bulk", "Capacitors", "Resistors"]
TITLES = {"Boards": "Bare boards", "Chips": "Chips", "Power": "Power", "Connectors": "Connectors", "Bulk": "Bulk capacitors of the modules"}


def resistor(value, package):
    """Every resistor value on the boards ends with its size. 0.1 % parts cost more."""
    m = re.fullmatch(r"([\d.]+[Rk])(?:_([\d.]+%))?_(0201|0402|0603)", value)
    if not m or not re.match(r"[RC]_%s_" % m[3], package):
        return None
    tolerance = m[2] or "1%"
    price = 0.10 if tolerance == "0.1%" else 0.002
    return ("Resistors", "any", f"{m[1].replace('R', ' Ohm').replace('k', ' kOhm')} {tolerance.replace('%', ' %')} {m[3]}", price, E, "", "")


def find(value, package):
    for (v, start), line in P.items():
        if v == value and package.startswith(start):
            if isinstance(line, str):
                return next(p for (v2, _), p in P.items() if v2 == line and not isinstance(p, str))
            return line
    return resistor(value, package)


def collect():
    rows, used, unknown, not_fitted = collections.OrderedDict(), set(), [], []
    for side, name in BOARDS.items():
        board = pcbnew.LoadBoard(str(ROOT / "hardware" / name / f"{name}.kicad_pcb"))
        for f in board.GetFootprints():
            value, package, ref = f.GetValue(), str(f.GetFPID().GetLibItemName()), f.GetReference()
            if NOT_A_PART.match(package) or value in SPLIT:
                continue
            if f.IsDNP():
                not_fitted.append(ref)
                continue
            if side == "Bridge":
                rows.setdefault(("Bridge", "2327679-1"), [("Bridge", "TE", "2327679-1", 4.83, D, "", "Socket for the card edge. Price from 10 pieces"), value, package, []])[3].append(ref)
                continue
            line = find(value, package)
            if line is None:
                unknown.append(f"{ref} {value} {package}")
                continue
            used.add((value, package))
            rows.setdefault((line[0], line[2]), [line, value, package, []])[3].append(ref)
    unused = [v for (v, start), line in P.items() if not any(u == v and p.startswith(start) for u, p in used)]
    if unknown or unused:
        sys.exit("Parts without a line: " + "; ".join(unknown) + "\nLines without a part: " + "; ".join(unused))
    return rows, sorted(not_fitted)


def table(rows):
    out = []
    for (section, _), (line, value, package, refs) in rows.items():
        qty = len(refs)
        out.append([section, qty, " ".join(sorted(refs)), value, package, line[1], line[2], line[3], round(qty * line[3], 2), line[4], line[5], line[6]])
    for section, qty, ref, maker, mpn, price, source, stock, note in EXTRA:
        out.append([section, qty, ref, "", "", maker, mpn, price, round(qty * price, 2), source, stock, note])
    order = SECTIONS + ["Bridge"]
    out.sort(key=lambda r: (order.index(r[0]), -r[8], r[2]))
    return out


def names(refs):
    """Short form of a long list of references for the page."""
    r = [refs] if refs in {e[2] for e in EXTRA} else refs.split(" ")
    return "`" + "`, `".join(r) + "`" if len(r) < 5 else f"`{r[0]}` and {len(r) - 1} more"


def entry(r):
    """One line of the CSV file as a line of the list on the page."""
    maker = "" if r[5] == "any" else r[5] + " "
    price = f"${r[7]:.2f}"
    source = f"Estimated at {price}" if r[9] == E else r[9].capitalize() if r[9].startswith("quote") else f"{r[9]} at {price}" + (f", {r[10]} in stock" if r[10] else "")
    note = r[11].rstrip(".").replace("Ohm", "Ω").replace(" uF", " µF").replace(" uH", " µH")     # the CSV file keeps plain letters
    return f"- **{r[1]} x {maker}`{r[6]}`, ${r[8]:.2f}.** {note}. {source}. ({names(r[2])})"


def pages(rows, total, fitted):
    groups = [(TITLES[s], [r for r in rows if r[0] == s]) for s in SECTIONS[:5]]
    small = [r for r in rows if r[0] in SECTIONS[5:]]
    cost = lambda part: sum(r[8] for r in part)
    out = ["| Group | Cost |", "| :--- | ---: |"]
    out += [f"| {title} | ${cost(part):.2f} |" for title, part in groups]
    out += [f"| Small parts | ${cost(small):.2f} |", f"| **Total for one card, without the bridge** | **${total:.2f}** |", "", f"The two boards carry {fitted} parts. Select a group to see them."]
    for title, part in groups:
        out += ["", "<details>", f"<summary><b>{title}: ${cost(part):.2f}</b></summary>", "", *map(entry, part), "", "</details>"]
    out += ["", "<details>", f"<summary><b>Small parts: ${cost(small):.2f}</b></summary>", ""]
    for section, label in (("Capacitors", "ceramic and electrolytic capacitors"), ("Resistors", "resistors, ferrite beads and lights")):
        part = [r for r in small if r[0] == section]
        out.append(f"- **{sum(r[1] for r in part)} {label}, ${cost(part):.2f}.** {len(part)} types, all in the CSV file.")
    return {"PARTS": "\n".join([*out, "", "</details>"])}


def main():
    rows, not_fitted = collect()
    rows = table(rows)
    card = [r for r in rows if r[0] != "Bridge"]
    total = round(sum(r[8] for r in card), 2)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow("section quantity references board_value footprint maker part_number unit_usd total_usd source stock note".split())
    w.writerows([[*r[:7], f"{r[7]:.3f}".rstrip("0").rstrip("."), f"{r[8]:.2f}", *r[9:]] for r in rows])
    files = {CSV: buf.getvalue()}
    doc = DOC.read_text(encoding="utf-8")
    fitted = sum(r[1] for r in card) - sum(e[1] for e in EXTRA) + 1      # + 1: J_SFP01, which is split into two lines
    for key, body in pages(rows, total, fitted).items():
        doc, n = re.subn(rf"(<!-- {key}:BEGIN[^\n]*-->\n).*?(<!-- {key}:END -->)", lambda m: m[1] + body + "\n" + m[2], doc, flags=re.S)
        if n != 1:
            sys.exit(f"{DOC.name}: block {key} not found")
    files[DOC] = doc
    old = [p.name for p, t in files.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
    if "--check" in sys.argv:
        if old:
            sys.exit("Not up to date: " + ", ".join(old))
    else:
        for p, t in files.items():
            p.write_text(t, encoding="utf-8")
    print(f"{fitted} fitted parts, {len(not_fitted)} places left empty ({', '.join(not_fitted)}), {len(rows)} lines, {total:.2f} USD for one card, "
          f"{sum(r[8] for r in rows if r[0] == 'Bridge'):.2f} USD for the bridge sockets")


if __name__ == "__main__":
    main()
