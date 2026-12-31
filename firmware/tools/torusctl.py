#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 ALENOC
# SPDX-License-Identifier: MIT
"""Reads the state of a TorusCore-A4 card and sends commands, through J_SWD and OpenOCD.

    torusctl.py status             state, power, temperatures, fans
    torusctl.py console            last characters of the selected module
    torusctl.py select 2           connect USB-C and the serial port to M2
    torusctl.py recover 2          restart M2 in USB recovery mode
    torusctl.py reset 2            restart M2
    torusctl.py stop | start       switch the modules off or on
    torusctl.py clear              clear a stored fault, then use start
    torusctl.py host-ready         the PC has set up the full power of the cable
    torusctl.py flash build/torus_a4.elf

The card keeps running while the state is read. "flash" stops it: both 12 V branches go off.
"""
import argparse
import pathlib
import struct
import subprocess
import sys
import tempfile

STATUS, SIZE, MAGIC, KEY = 0x20000000, 96, 0x34535254, 0x21444D43
STATES = ("standby", "wait for the cable", "power A", "start M0 and M1", "run, PCB-A only", "power B",
          "start M2 and M3", "run", "stopped", "FAULT")
FAULTS = ("none", "no valid 12 V cable", "cable changed while running", "slot or standby supply", "supply on PCB-A",
          "supply on PCB-B", "fan", "temperature", "sensor", "too much power", "controller restarted while running",
          "bridge removed", "no data from a module above 150 W")
FLAGS = ("slow down", "full fan speed", "module data missing", "PC ready", "bridge fitted", "PCB-B on", "hot kit")
COMMANDS = {"clear": 1, "start": 2, "stop": 3, "reset": 4, "recover": 5, "select": 6, "host-ready": 7}


def decode(data):
    """The layout is in src/status.h"""
    if len(data) != SIZE:
        raise ValueError("wrong length")
    names = ("magic version size uptime_ms state fault detail reset_flags flags cable rails duty limit_w power_w10 current_a "
             "current_b exhaust_c10 board_c10 rpm0 rpm1 standby_mv bus_errors sfp0 sfp1 mux slowest_ms").split()
    s = dict(zip(names, struct.unpack_from("<IHHI8B4H2h4H4B", data)))
    if s["magic"] != MAGIC or s["version"] != 1 or s["size"] != SIZE:
        raise ValueError("no TorusCore firmware found")
    s["modules"] = [struct.unpack_from("<2h2H", data, 44 + 8 * n) for n in range(4)]
    s["console"], s["console_next"], s["console_size"] = struct.unpack_from("<IHH", data, 76)
    s["done"], s["accepted"] = struct.unpack_from("<HH", data, 92)
    return s


def temperature(c10):
    return "no data" if c10 == -32768 else f"{c10 / 10:.1f} C"


def name(table, n):
    return table[n] if n < len(table) else f"unknown ({n})"


def report(s):
    lines = [f"State      {name(STATES, s['state'])}, up {s['uptime_ms'] / 1000:.0f} s"]
    if s["fault"]:
        lines.append(f"Fault      {s['fault']}: {name(FAULTS, s['fault'])}, detail {s['detail']}")
    lines += [
        f"Power      {s['power_w10'] / 10:.1f} W of {s['limit_w']} W, A {s['current_a'] / 1000:.2f} A, B {s['current_b'] / 1000:.2f} A",
        f"Air        exhaust {temperature(s['exhaust_c10'])}, board {temperature(s['board_c10'])}",
        f"Fans       {s['duty']} %, {s['rpm0']} and {s['rpm1']} rpm",
        f"Supplies   PCB-A {s['rails'] & 15:04b}, PCB-B {s['rails'] >> 4:04b}, standby {s['standby_mv']} mV",
        "Flags      " + (", ".join(t for i, t in enumerate(FLAGS) if s["flags"] >> i & 1) or "none"),
        f"Selected   M{s['mux']}, bus errors {s['bus_errors']}, slowest step {s['slowest_ms']} ms",
    ]
    for n, (case, memory, power, age) in enumerate(s["modules"]):
        lines.append(f"M{n}         " + ("no data" if age == 0xFFFF else
                     f"case {temperature(case)}, memory {temperature(memory)}, {power / 10:.1f} W, {age} ms ago"))
    return "\n".join(lines)


class Probe:
    def __init__(self, program="openocd", interface="interface/stlink.cfg"):
        self.start = [program, "-f", interface, "-f", "target/stm32g0x.cfg"]

    def run(self, *commands):
        call = list(self.start)
        for c in commands:
            call += ["-c", c]
        done = subprocess.run(call, capture_output=True, text=True, timeout=60)
        if done.returncode:
            sys.exit("OpenOCD failed:\n" + done.stderr[-1500:])

    def read(self, address, size):
        with tempfile.TemporaryDirectory() as folder:
            file = pathlib.Path(folder) / "memory"
            self.run("init", f"dump_image {{{file.as_posix()}}} {address:#x} {size}", "shutdown")
            return file.read_bytes()

    def status(self):
        try:
            return decode(self.read(STATUS, SIZE))
        except ValueError as e:
            sys.exit(str(e))

    def command(self, number, argument):
        before = self.status()["done"]
        # The key goes last: the controller reads the other two only when it sees the key
        self.run("init", f"mwh {STATUS + 88:#x} {number}", f"mwh {STATUS + 90:#x} {argument}",
                 f"mww {STATUS + 84:#x} {KEY:#x}", "sleep 100", "shutdown")
        after = self.status()
        return after["done"] == before + 1 & 0xFFFF and after["accepted"] == 1, after

    def flash(self, image):
        # The last step reloads the option bytes. Without it an empty chip starts the ST boot loader again
        self.run("init", "reset halt", f"program {{{pathlib.Path(image).resolve().as_posix()}}} verify", "stm32l4x option_load 0", "shutdown")


def main(arguments=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["status", "console", "flash", *COMMANDS])
    p.add_argument("argument", nargs="?", help="module 0 to 3, or the image for flash")
    p.add_argument("--openocd", default="openocd")
    p.add_argument("--interface", default="interface/stlink.cfg", help="OpenOCD file of the debug probe")
    a = p.parse_args(arguments)
    probe = Probe(a.openocd, a.interface)
    if a.command == "flash":
        if not a.argument or not pathlib.Path(a.argument).is_file():
            p.error("flash needs the .elf image")
        probe.flash(a.argument)
        print("Written and verified.")
    elif a.command == "status":
        print(report(probe.status()))
    elif a.command == "console":
        s = probe.status()
        data = probe.read(s["console"], s["console_size"])
        text = (data[s["console_next"]:] + data[:s["console_next"]]).replace(b"\0", b"")
        print(text.decode("utf-8", "replace"))
    else:
        module = 0
        if a.command in ("reset", "recover", "select"):
            if a.argument not in ("0", "1", "2", "3"):
                p.error("this command needs a module from 0 to 3")
            module = int(a.argument)
        ok, s = probe.command(COMMANDS[a.command], module)
        print(report(s))
        if not ok:
            sys.exit("The card refused the command in this state.")


if __name__ == "__main__":
    main()
