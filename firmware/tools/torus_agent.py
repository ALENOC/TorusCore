#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 ALENOC
# SPDX-License-Identifier: MIT
"""Sends the temperature of a module to the controller of the card. Runs on the module, under Linux.

The module answers on I2C0 at address 0x64 as a small memory (Linux driver "slave-24c02").
The controller reads our record and writes the state of the card next to it. Set it up once per start:

    echo slave-24c02 0x1064 > /sys/bus/i2c/devices/i2c-0/new_device
    torus_agent.py

The kernel needs CONFIG_I2C_SLAVE and CONFIG_I2C_SLAVE_EEPROM, and an I2C driver with target mode.
Without this record the fans stay at full speed and the card stops above 150 W.
"""
import argparse
import glob
import os
import struct
import subprocess
import sys
import time

MEMORY = "/sys/bus/i2c/devices/0-1064/slave-eeprom"
CARD, CARD_SIZE, NONE = 0x40, 24, -32768
THROTTLE = 1


def crc8(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc << 1 ^ 7 if crc & 128 else crc << 1) & 255
    return crc


def record(sequence, case, memory=None, watts=0.0, host_ready=False):
    c10 = lambda t: NONE if t is None else max(-32767, min(32767, round(t * 10)))
    data = struct.pack("<cBBBhhH5x", b"T", 1, sequence & 255, bool(host_ready), c10(case), c10(memory),
                       max(0, min(65535, round(watts * 10))))
    return data + bytes([crc8(data)])


def card(data):
    """State of the card, or None when the record is not valid"""
    if len(data) != CARD_SIZE or data[:2] != b"C\x01" or crc8(data[:-1]) != data[-1]:
        return None
    names = "sequence flags state fault limit_w power_w10 exhaust_c10 board_c10 rpm0 rpm1 duty sfp0 sfp1 module".split()
    return dict(zip(names, struct.unpack_from("<4BHHhhHH4B", data, 2)))


def number(path, scale):
    with open(path) as f:
        return int(f.read()) / scale


def hottest(paths):
    """Highest temperature. An error is not hidden: a missing sensor must stop the records"""
    if not paths:
        raise OSError("no temperature sensor found")
    return max(number(p, 1000) for p in paths)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--memory", default=MEMORY, help="file of the slave-24c02 driver")
    p.add_argument("--case", nargs="+", default=sorted(glob.glob("/sys/class/thermal/thermal_zone*/temp")),
                   help="temperature files in 1/1000 C, the highest value counts")
    p.add_argument("--offset", type=float, default=0, help="Celsius to add, for example -4. The sensors are inside the chip and show "
                   "about 3 to 6 C more than its surface at 50 W (estimate). Without a correction the card is on the safe side")
    p.add_argument("--memory-temp", nargs="+", help="temperature files of the memory")
    p.add_argument("--power", help="hwmon power file in microwatts")
    p.add_argument("--host-ready", help="file that exists after the PC has set up the full power of the cable")
    p.add_argument("--hook", help="program to start with 'throttle' or 'normal' when the card asks to slow down or stops asking")
    a = p.parse_args()

    sequence, slow = 0, None
    try:
        fd = os.open(a.memory, os.O_RDWR)
    except OSError as e:
        sys.exit(f"{e}\nSee the set-up command at the top of this file.")
    while True:
        try:
            data = record(sequence, hottest(a.case) + a.offset, hottest(a.memory_temp) if a.memory_temp else None,
                          number(a.power, 1e6) if a.power else 0, bool(a.host_ready) and os.path.exists(a.host_ready))
            os.pwrite(fd, data, 0)
            sequence += 1
        except (OSError, ValueError) as e:
            print(f"no record sent: {e}", file=sys.stderr, flush=True)
        state = card(os.pread(fd, CARD_SIZE, CARD))
        if state and bool(state["flags"] & THROTTLE) != slow:
            slow = bool(state["flags"] & THROTTLE)
            print("the card asks to slow down" if slow else "normal speed", flush=True)
            if a.hook:
                subprocess.Popen([a.hook, "throttle" if slow else "normal"])
        time.sleep(0.5)


if __name__ == "__main__":
    main()
