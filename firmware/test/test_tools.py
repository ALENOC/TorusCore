# SPDX-FileCopyrightText: 2026 ALENOC
# SPDX-License-Identifier: MIT
"""Checks the two tools against the C code of the firmware, and torusctl.py against a false OpenOCD."""
import ctypes
import os
import pathlib
import stat
import struct
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "tools"))
import torus_agent as agent  # noqa: E402
import torusctl as ctl  # noqa: E402

FALSE_OPENOCD = '''#!%s
import re, sys, pathlib
memory = pathlib.Path(%r)
data = bytearray(memory.read_bytes())
for c in (sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "-c"):
    m = re.fullmatch(r"dump_image \\{(.+)\\} (0x[0-9a-f]+) (\\d+)", c)
    if m:
        at = int(m[2], 16) - 0x20000000
        pathlib.Path(m[1]).write_bytes(data[at:at + int(m[3])])
    m = re.fullmatch(r"mw([hw]) (0x[0-9a-f]+) (\\S+)", c)
    if m:
        size, at = {"h": 2, "w": 4}[m[1]], int(m[2], 16) - 0x20000000
        data[at:at + size] = int(m[3], 0).to_bytes(size, "little")
        if at == 84 and int(m[3], 0) == 0x21444D43:
            data[84:88] = bytes(4)
            data[92] += 1
            data[94] = data[88] in (1, 4)
memory.write_bytes(data)
'''


def main():
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        library = folder / "control.so"
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-shared", "-fPIC", str(HERE.parent / "src/control.c"), "-o", str(library)], check=True)
        c = ctypes.CDLL(str(library))
        c.control_module.restype = ctypes.c_bool
        c.crc8.restype = ctypes.c_uint8
        control = ctypes.create_string_buffer(8192)

        # record of a module: written by the tool, read by the firmware
        for i, r in enumerate((agent.record(1, 45.3), agent.record(2, -5, 81.2, 47.6, True), agent.record(3, 9999, None, 99999))):
            assert len(r) == 16 and c.crc8(r[:15], 15) == r[15] == agent.crc8(r[:15]), r
            assert c.control_module(control, 0, r) == (i < 2 or c.control_module(control, 1, r)), i
        assert agent.record(5, 45.3)[4:8] == struct.pack("<hh", 453, -32768)

        # record of the card: written by the firmware, read by the tool
        r = ctypes.create_string_buffer(24)
        c.control_card(control, 2, r)
        s = agent.card(r.raw)
        assert s and s["module"] == 2 and s["state"] == 0, r.raw
        for bit in range(192):
            bad = bytearray(r.raw)
            bad[bit // 8] ^= 1 << bit % 8
            assert agent.card(bytes(bad)) is None

        # status block
        block = struct.pack("<IHHI8B4H2h4H4B", ctl.MAGIC, 1, 96, 61000, 7, 0, 0, 0, 0x30, 0, 0xFF, 40, 300, 1234, 5000, 5100, 412, -32768,
                            6000, 6100, 3300, 0, 0x80, 4, 1, 5)
        block += b"".join(struct.pack("<2h2H", 500 + n, -32768, 120, 0xFFFF if n == 3 else 200) for n in range(4))
        block += struct.pack("<IHHIHHHH", 0x20000080, 5, 16, 0, 0, 0, 0, 0)
        memory = folder / "ram"
        memory.write_bytes(block + bytes(32) + b"WORLD hello, new")
        probe = folder / "openocd"
        probe.write_text(FALSE_OPENOCD % (sys.executable, str(memory)))
        probe.chmod(probe.stat().st_mode | stat.S_IXUSR)

        def tool(*a):
            return subprocess.run([sys.executable, str(HERE.parent / "tools/torusctl.py"), *a, "--openocd", str(probe)], capture_output=True, text=True)
        out = tool("status")
        assert out.returncode == 0, out.stderr
        for text in ("State      run, up 61 s", "123.4 W of 300 W", "exhaust 41.2 C, board no data", "bridge fitted, PCB-B on", "M0         case 50.0 C", "M3         no data"):
            assert text in out.stdout, (text, out.stdout)
        assert tool("console").stdout.strip() == "hello, newWORLD"
        assert tool("reset", "2").returncode == 0 and memory.read_bytes()[88:92] == b"\x04\0\x02\0"
        assert tool("start").returncode == 1                        # refused by the card
        assert tool("reset", "4").returncode == 2 and tool("reset").returncode == 2
        memory.write_bytes(bytes(256))
        assert "no TorusCore firmware" in tool("status").stderr
    header = (HERE.parent / "src/control.h").read_text()
    assert header.split("enum state {")[1].split("}")[0].count("ST_") == len(ctl.STATES)
    assert header.split("enum fault {")[1].split("}")[0].count("F_") == len(ctl.FAULTS)
    print("TOOL TESTS PASSED")


if __name__ == "__main__":
    main()
