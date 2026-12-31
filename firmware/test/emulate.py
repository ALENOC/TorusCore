# SPDX-FileCopyrightText: 2026 ALENOC
# SPDX-License-Identifier: MIT
"""Runs the real image of the controller in an emulator, connected to the model of the card.

    pip install unicorn
    make emulate

The peripherals of the STM32G030 are modelled at register level, from ST RM0454. An access to a
peripheral without clock, a wrong pin function or a missing step stops the test.
"""
import ctypes
import pathlib
import struct
import sys

import unicorn as u
from unicorn import arm_const as r

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import torusctl  # noqa: E402

CLOCK = 16_000_000
TICK = 1e-4                         # the only interrupt of the firmware
COUNT = 1100                        # instructions in one tick, on average 1.45 cycles each
RETURN = 0xFFFFFFF8
STATE = "STANDBY CABLE POWER_A RELEASE_A RUN_A POWER_B RELEASE_B RUN_AB STOPPED FAULT".split()
MODER, OTYPER, PUPDR, IDR, ODR, BSRR, AFRL, AFRH = 0, 4, 0xC, 0x10, 0x14, 0x18, 0x20, 0x24


class Stop(Exception):
    pass


class Card:
    """The model in test/card.c"""

    def __init__(self, path):
        self.lib = ctypes.CDLL(path)
        self.lib.card_advance.argtypes = [ctypes.c_double]
        self.lib.set.argtypes = [ctypes.c_char_p, ctypes.c_uint, ctypes.c_double]
        self.lib.get.argtypes = [ctypes.c_char_p, ctypes.c_uint]
        self.lib.get.restype = ctypes.c_double
        self.adc = (ctypes.c_uint16 * 4)()
        self.lib.card_start()

    def set(self, name, value, n=0):
        self.lib.set(name.encode(), n, float(value))

    def get(self, name, n=0):
        return self.lib.get(name.encode(), n)

    def i2c(self, address, tx, count):
        rx = (ctypes.c_uint8 * max(count, 1))()
        ok = self.lib.card_i2c(address, bytes(tx), len(tx), rx, count) == 0
        return ok, list(rx[:count])


class Controller:
    def __init__(self, image, card):
        self.card = card
        self.flash, self.symbols = self.read_elf(image)
        self.backup = [0, 0]
        self.time = 0.0
        self.resets = 0
        self.power_on()

    @staticmethod
    def read_elf(path):
        data = open(path, "rb").read()
        flash = bytearray(b"\xff" * 0x10000)
        offset, size, count = struct.unpack_from("<I", data, 28)[0], *struct.unpack_from("<HH", data, 42)
        for i in range(count):
            kind, start, _, physical, length = struct.unpack_from("<5I", data, offset + i * size)
            if kind == 1 and length:
                assert 0x08000000 <= physical and physical + length <= 0x08010000, "segment outside the flash"
                flash[physical - 0x08000000:physical - 0x08000000 + length] = data[start:start + length]
        sections, size, count = struct.unpack_from("<I", data, 32)[0], *struct.unpack_from("<HH", data, 46)
        heads = [struct.unpack_from("<10I", data, sections + i * size) for i in range(count)]
        symbols = {}
        for h in heads:
            if h[1] == 2:
                names = heads[h[6]][4]
                for i in range(h[4], h[4] + h[5], 16):
                    name, value = struct.unpack_from("<II", data, i)
                    symbols[data[names + name:data.index(b"\0", names + name)].decode()] = value
        return bytes(flash), symbols

    # ------------------------------------------------------------ reset and time

    def power_on(self):
        self.backup = [0x54520601, 0x52554E21]      # worst case of ES0486 2.2.10: old values that look valid
        self.domain = 0x01008101                    # and pins taken by the slow oscillator
        self.reset(0x0C)                            # power and pin flags

    def reset(self, flags):
        self.resets += 1
        self.flags = flags
        self.uc = uc = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_THUMB | u.UC_MODE_MCLASS)
        uc.ctl_set_cpu_model(r.UC_CPU_ARM_CORTEX_M0)
        uc.mem_map(0x08000000, 0x10000, u.UC_PROT_READ | u.UC_PROT_EXEC)
        uc.mem_write(0x08000000, self.flash)
        uc.mem_map(0x20000000, 0x2000)
        uc.mem_write(0x20000000, b"\xa5" * 0x2000)                      # the memory is not empty after power-up
        uc.mem_map(0x1FFF7000, 0x1000, u.UC_PROT_READ)
        uc.mem_write(0x1FFF75AA, struct.pack("<H", 1655))
        for base, size in ((0x40000000, 0x23000), (0x50000000, 0x2000), (0xE000E000, 0x1000)):
            uc.mmio_map(base, size, self.read, base, self.write, base)
        self.reg = {}
        for port in (0, 1, 2, 3, 5):
            self.reg[0x50000000 + 0x400 * port] = 0xEBFFFFFF if port == 0 else 0xFFFFFFFF
        self.reg[0x50000000 + PUPDR] = 0x24000000
        self.dog = None
        self.tx, self.rx, self.left, self.i2c_flags, self.busy = [], [], 0, 0, 0.0
        self.edges = self.polls = 0
        self.pulses = [self.card.lib.pins_tach(n) for n in range(2)]
        self.console = 0
        self.hung = self.in_fault = False
        stack, start = struct.unpack_from("<II", self.flash)
        uc.reg_write(r.UC_ARM_REG_MSP, stack)
        uc.reg_write(r.UC_ARM_REG_SP, stack)
        self.pc = start | 1
        self.outputs()

    def need_clock(self, address):
        page = address & ~0x3FF
        clock = {0x40004400: (0x3C, 17), 0x40005400: (0x3C, 21), 0x40007000: (0x3C, 28), 0x40015800: (0x3C, 27), 0x4000B000: (0x3C, 10),
                 0x40012400: (0x40, 20), 0x40012C00: (0x40, 11), 0x40014800: (0x40, 18), 0x40010000: (0x40, 0),
                 0x40020000: (0x38, 0), 0x40020800: (0x38, 0)}.get(page)
        if address >= 0x50000000 and address < 0x50002000:
            clock = (0x34, (address - 0x50000000) // 0x400)
        if clock and not self.reg.get(0x40021000 + clock[0], 0) >> clock[1] & 1:
            raise Stop(f"access to {address:#x} without clock")

    # ------------------------------------------------------------ registers

    def read(self, uc, offset, size, base):
        address = base + offset
        if size != 4 or address & 3:
            self.error = f"access of {size} bytes at {address:#x}"
            uc.emu_stop()
            return 0
        try:
            self.need_clock(address)
        except Stop as e:
            self.error = str(e)
            uc.emu_stop()
            return 0
        if 0x50000000 <= address < 0x50002000 and offset % 0x400 == IDR:
            return self.levels(offset // 0x400)
        if address == 0x40021060:
            return self.flags << 24
        if address == 0x4002105C:
            return self.domain
        if address == 0x40021810:
            return self.edges
        if address == 0x40005418:
            return self.i2c_status()
        if address == 0x40005424:
            self.i2c_flags &= ~4
            value = self.rx.pop(0)
            self.busy = self.time + 9e-5
            self.i2c_flags |= 4 if self.rx else 0x20
            return value
        if address == 0x4000300C:
            return 0
        if address == 0x4002000C and self.reg.get(0x40020008, 0) & 1:
            return self.reg[address] - self.console % self.reg[address]
        if address in (0x4000B100, 0x4000B104):
            return self.backup[(address - 0x4000B100) // 4]
        return self.reg.get(address, 0)

    def write(self, uc, offset, size, value, base):
        address = base + offset
        try:
            if size != 4 or address & 3:
                raise Stop(f"access of {size} bytes at {address:#x}")
            self.need_clock(address)
            self.store(address, value)
        except Stop as e:
            self.error = str(e)
            uc.emu_stop()

    def store(self, address, value):
        g = self.reg.get
        if 0x50000000 <= address < 0x50002000:
            port, register = address & ~0x3FF, address & 0x3FF
            if register == BSRR:
                self.reg[port + ODR] = (g(port + ODR, 0) & ~(value >> 16)) | value & 0xFFFF
            else:
                self.reg[address] = value
            self.outputs()
            return
        if address == 0x40021060:
            if value >> 23 & 1:
                self.flags = 0
            return
        if address == 0x4002105C:
            if g(0x40007000, 0) >> 8 & 1:
                self.domain = value
                if value >> 16 & 1:
                    self.backup = [0, 0]
            return
        if address == 0x40021810:
            self.edges &= ~value
            return
        if address in (0x4000B100, 0x4000B104):
            if g(0x40007000, 0) >> 8 & 1:
                self.backup[(address - 0x4000B100) // 4] = value
            return
        if address == 0x40003000:                                       # watchdog
            if value == 0xCCCC:
                self.dog = self.time
            elif value == 0xAAAA and self.dog is not None:
                self.dog = self.time
            return
        if address == 0x40012400:                                       # ADC flags are cleared by a 1
            self.reg[address] = g(address, 0) & ~value
            return
        if address == 0x40012428:
            self.reg[0x40012400] = g(0x40012400, 0) | 1 << 13
        if address == 0x40012408:
            self.adc(value)
            return
        if address == 0x4000541C:
            self.i2c_flags &= ~(value & 0x3F38)
            return
        if address == 0x40005428:
            self.i2c_flags &= ~2
            self.tx.append(value & 0xFF)
            self.left -= 1
            self.busy = self.time + 9e-5
            if self.left:
                self.i2c_flags |= 2
            elif g(0x40005404) >> 25 & 1:                                # the last byte, then a stop
                self.card.i2c(self.address, self.tx, 0)
                self.tx = []
                self.i2c_flags |= 0x20
            else:
                self.i2c_flags |= 0x40
            return
        self.reg[address] = value
        if address == 0x40005400 and not value & 1:
            self.tx, self.rx, self.i2c_flags = [], [], 0
        if address == 0x40005404 and value >> 13 & 1:
            self.i2c_start(value)
        if 0x40012C00 <= address < 0x40013000 or 0x40014800 <= address < 0x40014C00:
            self.outputs()

    def adc(self, value):
        old = self.reg.get(0x40012408, 0)
        new = (old | value) & 0x7FFFFFFF & ~4                           # calibration and conversion end at once
        flags = self.reg.get(0x40012400, 0)
        if value >> 31:
            if old & 1:
                raise Stop("ADC calibration while it is on")
            self.calibrated = True
        if value & 1:
            if not old >> 28 & 1 or not self.calibrated:
                raise Stop("ADC started without regulator or calibration")
            flags |= 1
        if value & 4:
            channel = {1: 0, 2: 1, 1 << 8: 2, 1 << 13: 3}[self.reg[0x40012428]]
            if not new & 1 or channel == 3 and not self.reg.get(0x40012708, 0) >> 22 & 1:
                raise Stop("ADC conversion without ADC or reference")
            self.reg[0x40012440] = self.sample[channel]
            flags |= 4
        self.reg[0x40012400] = flags
        self.reg[0x40012408] = new

    def pin(self, port, n):
        base = 0x50000000 + 0x400 * port
        mode = self.reg.get(base, 0) >> 2 * n & 3
        function = self.reg.get(base + (AFRL if n < 8 else AFRH), 0) >> 4 * (n % 8) & 15
        return mode, function, self.reg.get(base + ODR, 0) >> n & 1, self.reg.get(base + OTYPER, 0) >> n & 1

    def duty(self):
        """Duty at the fan connectors, 100 when the pins do not drive the gates."""
        result = []
        for port, n, timer, compare, enable, on, position in ((0, 9, 0x40012C00, 0x38, 0x20, 4, 12), (1, 7, 0x40014800, 0x34, 0x20, 2, 4)):
            g = lambda x: self.reg.get(timer + x, 0)
            mode, function, _, _ = self.pin(port, n)
            if mode != 2:
                result.append(100 if mode == 3 or not self.pin(port, n)[2] else 0)
                continue
            if function != 2:
                raise Stop("wrong pin function for the fans")
            if not (g(0) & 1 and g(0x44) >> 15 & 1 and g(enable) >> on & 1):
                result.append(100)
                continue
            if g(0x18) >> position & 7 != 6 or CLOCK / (g(0x28) + 1) / (g(0x2C) + 1) != 25000:
                raise Stop("fan signal is not a 25 kHz PWM")
            result.append(round(100 - 100 * min(g(compare), g(0x2C) + 1) / (g(0x2C) + 1)))
        return min(result)

    def outputs(self):
        def driven_low(port, n):
            mode, _, level, _ = self.pin(port, n)
            return mode == 1 and not level

        def high(port, n):                                              # these lines have a pull-down
            mode, _, level, _ = self.pin(port, n)
            return mode == 1 and level
        for port, n in ((0, 11), *((1, x) for x in range(3, 7)), *((3, x) for x in range(4))):
            mode, _, _, open_drain = self.pin(port, n)
            if mode == 1 and not open_drain:
                raise Stop(f"port {port} pin {n} is not open drain")
        self.enable = high(0, 8), high(2, 7)
        bits = self.enable[0] | self.enable[1] << 1 | (not driven_low(0, 11)) << 2
        for n in range(4):
            bits |= (not driven_low(3, n)) << (3 + n) | driven_low(1, 3 + n) << (7 + n)
        self.bits = bits
        self.card.lib.pins_out(bits, self.duty())

    def levels(self, port):
        i = self.inputs
        rails_a, rails_b = i >> 2 & 15, i >> 6 & 15
        if not i >> 10 & 1:                                             # without PCB-B these inputs float
            for p, n, bit in ((1, 2, 2), (0, 6, 4), (0, 7, 8)):
                if self.reg[0x50000000 + 0x400 * p + PUPDR] >> 2 * n & 3 != 2:
                    rails_b |= bit
        else:                                                           # pull-up of 100 kOhm against the pull-down
            if self.reg[0x50000400 + PUPDR] >> 4 & 3 == 2:
                rails_b &= ~2
        value = {
            0: (rails_a >> 2 & 3) << 4 | (rails_b >> 2 & 3) << 6 | (not i >> 11 & 1) << 10 | 1 << 3,
            1: (rails_a >> 1 & 1) << 1 | (rails_b >> 1 & 1) << 2 | (i >> 1 & 1) << 10 | (rails_a & 1) << 11 | (rails_b & 1) << 12 |
               (i & 1) << 13 | (i >> 12 & 3) << 14 | (0x300 if i >> 14 & 1 else 0),
            2: (not i >> 10 & 1) << 6, 3: 0, 5: 0}[port]
        base = 0x50000000 + 0x400 * port
        for n in range(16):
            if self.reg.get(base, 0) >> 2 * n & 3 == 1 and not self.pin(port, n)[2]:
                value &= ~(1 << n)
        return value

    # ------------------------------------------------------------ I2C1

    def i2c_start(self, value):
        if self.pin(1, 8)[:2] != (2, 6) or self.pin(1, 9)[:2] != (2, 6) or not (self.pin(1, 8)[3] and self.pin(1, 9)[3]):
            raise Stop("I2C pins not ready")
        t = self.reg[0x40005410]
        low, high = ((t >> 28) + 1) * ((t & 255) + 1) / CLOCK, ((t >> 28) + 1) * ((t >> 8 & 255) + 1) / CLOCK
        if low < 4.7e-6 or high < 4.0e-6:
            raise Stop("I2C faster than 100 kHz")
        self.address, self.left = value >> 1 & 0x7F, value >> 16 & 255
        self.busy = self.time + 9e-5
        if not self.card.lib.card_i2c_free():
            return                                                      # the clock stays low, nothing happens
        if value >> 10 & 1:
            ok, self.rx = self.card.i2c(self.address, self.tx, self.left)
            self.tx = []
            self.i2c_flags = 4 if ok else 0x30
        else:
            self.tx = []
            self.i2c_flags = 2 if self.card.i2c(self.address, [], 0)[0] else 0x30

    def i2c_status(self):
        self.polls += 1
        if self.polls % 97 == 0:                                        # false bus errors, ES0486 2.8.2
            self.i2c_flags |= 0x100
        return self.i2c_flags if self.time >= self.busy else self.i2c_flags & 0x100

    # ------------------------------------------------------------ processor

    def interrupt(self):
        """SysTick: the processor saves eight registers, runs the handler and restores them."""
        uc, names = self.uc, (r.UC_ARM_REG_R0, r.UC_ARM_REG_R1, r.UC_ARM_REG_R2, r.UC_ARM_REG_R3, r.UC_ARM_REG_R12, r.UC_ARM_REG_LR)
        saved, flags, stack = [uc.reg_read(x) for x in names], uc.reg_read(r.UC_ARM_REG_XPSR), uc.reg_read(r.UC_ARM_REG_SP)
        uc.reg_write(r.UC_ARM_REG_SP, (stack - 32) & ~7)
        uc.mem_write((stack - 32) & ~7, b"\x5a" * 32)
        uc.reg_write(r.UC_ARM_REG_LR, RETURN | 1)
        self.go(struct.unpack_from("<I", self.flash, 15 * 4)[0], RETURN, 5000)
        if uc.reg_read(r.UC_ARM_REG_PC) & ~1 != RETURN:
            raise Stop("the interrupt does not end")
        for x, value in zip(names, saved):
            uc.reg_write(x, value)
        uc.reg_write(r.UC_ARM_REG_XPSR, flags)
        uc.reg_write(r.UC_ARM_REG_SP, stack)

    def go(self, pc, until, count):
        self.error = None
        try:
            self.uc.emu_start(pc | 1, until, count=count)
        except u.UcError as e:
            if self.error is None and self.uc.reg_read(r.UC_ARM_REG_PC) & ~1 != RETURN:
                raise Stop(f"processor stopped: {e}, address {self.uc.reg_read(r.UC_ARM_REG_PC):#x}") from None
        if self.error:
            raise Stop(self.error)

    def tick(self):
        self.inputs = self.card.lib.pins_in(self.card.adc)
        self.sample = list(self.card.adc)
        if not self.hung:
            self.go(self.pc, 0, COUNT)
            while self.uc.reg_read(r.UC_ARM_REG_PRIMASK):
                self.go(self.uc.reg_read(r.UC_ARM_REG_PC), 0, 1)
            self.pc = self.uc.reg_read(r.UC_ARM_REG_PC) | 1
        self.card.lib.card_advance(TICK)
        self.time += TICK
        for n, (line, port) in enumerate(((14, 2), (1, 5))):
            pulses = self.card.lib.pins_tach(n)
            if pulses != self.pulses[n]:
                self.pulses[n] = pulses
                select = self.reg.get(0x40021860 + line // 4 * 4, 0) >> 8 * (line % 4) & 255
                if select == port and self.reg.get(0x40021804, 0) >> line & 1 and self.reg.get(0x40021880, 0) >> line & 1:
                    self.edges |= 1 << line
        if self.reg.get(0xE000E010, 0) == 7 and not self.hung and not self.in_fault:
            if self.reg[0xE000E014] + 1 != CLOCK * TICK:
                raise Stop("wrong tick")
            self.interrupt()
        if self.dog is not None:
            limit = (self.reg[0x40003008] + 1) * (4 << self.reg[0x40003004]) / 32000
            if self.time - self.dog > limit:
                self.reset(0x24)                                        # watchdog and pin flags

    def run(self, seconds, until=None):
        end = self.time + seconds
        while self.time < end:
            self.tick()
            if until and until():
                return True
        return until is None

    # ------------------------------------------------------------ debug port

    def status(self):
        d = bytes(self.uc.mem_read(self.symbols["torus_status"], 96))
        names = ("magic version size uptime state fault detail reset flags cable rails duty limit power ia ib exhaust board rpm0 rpm1 "
                 "vdd errors sfp0 sfp1 mux slowest").split()
        s = dict(zip(names, struct.unpack_from("<IHHI8B4H2h4H4B", d)))
        s["module"] = [struct.unpack_from("<2h2H", d, 44 + 8 * n) for n in range(4)]
        s["console"], s["next"] = struct.unpack_from("<IH", d, 76)
        s["done"], s["accepted"] = struct.unpack_from("<HH", d, 92)
        s["state"] = STATE[s["state"]] if s["state"] < len(STATE) else "?"   # not written yet after a reset
        return s

    def command(self, number, argument=0):
        done = self.status()["done"]
        self.uc.mem_write(self.symbols["torus_status"] + 88, struct.pack("<HH", number, argument))
        self.uc.mem_write(self.symbols["torus_status"] + 84, struct.pack("<I", 0x21444D43))
        self.run(0.03)
        s = self.status()
        assert s["done"] == done + 1, "the command was not read"
        return s["accepted"] == 1

    def serial(self, text):
        """Characters from the selected module, through the DMA channel."""
        ccr, base, length = (self.reg.get(x, 0) for x in (0x40020008, 0x40020014, 0x4002000C))
        assert ccr == 0xA1 and self.reg[0x40020800] == 52 and self.reg[0x40020010] == 0x40004424, "DMA not ready"
        assert self.reg[0x40004400] == 0xD and self.reg[0x40004408] == 0x40 and self.reg[0x4000440C] == 139, "UART not ready"
        assert self.pin(0, 3)[:2] == (2, 1), "UART pin not ready"
        for c in text:
            self.uc.mem_write(base + self.console % length, bytes([c]))
            self.console += 1


def main():
    if sys.byteorder != "little":
        sys.exit("little-endian computer needed")
    card = Card(sys.argv[2])
    chip = Controller(sys.argv[1], card)
    part = sys.argv[3] if len(sys.argv) > 3 else "all"

    def check(condition, text):
        s = chip.status()
        if not condition:
            sys.exit(f"FAILED: {text}\n  {chip.time:.3f} s {s}")
        print(f"  {chip.time:7.2f} s  {text}")

    def off():
        return chip.enable == (0, 0)

    def fault(number):
        s = chip.status()
        return s["state"] == "FAULT" and s["fault"] == number and off()

    def reset_within(seconds):
        count = chip.resets
        return chip.run(seconds, lambda: chip.resets > count)

    card.set("boot_s", 1.0)
    card.set("sfp", 1, 1)
    if not off() or chip.duty() != 100:
        sys.exit("FAILED: a branch is on before the program starts")
    chip.run(0.02)
    check(off() and chip.bits >> 3 & 15 == 0 and chip.duty() == 100, "after power-up both branches are off and the modules are in reset")
    check(chip.domain == 0 and chip.backup == [0, 0], "old values in the backup registers are ignored")
    chip.reg[0x40015808] = 0x1800                                       # OpenOCD does this at every connection
    chip.run(0.05)
    check(chip.reg[0x40015808] == 0x1800, "modules off: a debugger can stop the program")
    check(chip.run(3, lambda: chip.enable[0]), "branch A on")
    chip.reg[0x40015808] = 0x1800
    chip.run(0.02)
    check(chip.reg[0x40015808] == 0x800, "modules on: the watchdog also runs when a debugger stops the program")
    check(chip.run(3, lambda: chip.bits >> 3 & 3 == 3) and min(card.get("rpm", 0), card.get("rpm", 1)) > 8500, "M0 and M1 start with both fans at speed")
    check(int(card.get("expander", 2)) == 0x80 and int(card.get("expander", 3)) == 0x30 and int(card.get("expander", 7)) == 0x0D, "port 1 uses SFP+, port 0 the SSD")
    check(chip.run(3, lambda: chip.enable[1]), "branch B on")
    chip.run(9)
    s = chip.status()
    check(s["magic"] == 0x34535254 and s["size"] == 96 and s["state"] == "RUN_AB" and s["fault"] == 0, "all modules run")
    check(all(m[0] > 250 and m[3] < 1500 for m in s["module"]) and card.get("conflicts") == 0, "temperatures of the four modules arrive")
    check(abs(s["power"] / 10 - card.get("watts")) < 3 and abs(s["exhaust"] / 10 - card.get("exhaust")) < 1 and abs(s["vdd"] - 3300) < 15,
          f"power {s['power'] / 10} W, exhaust {s['exhaust'] / 10} C, supply {s['vdd']} mV")
    check(abs(s["rpm0"] - card.get("rpm", 0)) < 300 and s["duty"] < 100, f"fans {s['duty']} %, {s['rpm0']} rpm")
    block = torusctl.decode(bytes(chip.uc.mem_read(torusctl.STATUS, torusctl.SIZE)))
    check(block["state"] == 7 and block["power_w10"] == s["power"] and block["modules"] == s["module"], "tools/torusctl.py reads the same values")
    check(s["slowest"] <= 12 and s["errors"] == 0, f"slowest step {s['slowest']} ms")
    guard = chip.symbols["stack_limit"]
    memory = bytes(chip.uc.mem_read(guard + 4, 0x20002000 - guard - 4))
    used = len(memory) - next(i for i, b in enumerate(memory) if b != 0xA5)
    check(used < len(memory) - 512, f"stack: {used} of {len(memory)} bytes")

    if part in ("all", "faults"):
        card.set("fan", 0, 1)
        check(chip.run(3, lambda: fault(6)), "fan 1 stops: card off")
        chip.run(0.2)
        check(int(card.get("expander", 6)) == 0xFF and int(card.get("expander", 7)) == 0xFF, "no pin drives a chip without supply")
        chip.hung = True
        check(reset_within(0.6) and off(), "the program hangs: the watchdog resets the controller")
        chip.run(1)
        check(fault(6), "the fault is still there after the reset")
        card.set("fan", 1, 1)
        check(not chip.command(2) and off(), "no start before the fault is cleared")
        check(chip.command(1) and chip.run(0.5) and chip.status()["state"] == "STOPPED" and off(), "fault cleared, card still off")
        check(chip.command(2) and chip.run(8, lambda: chip.enable == (1, 1)), "start by command")
        chip.run(1)
        chip.hung = True
        check(reset_within(0.6) and off(), "the program hangs under power: both branches off after the reset")
        chip.run(1)
        check(fault(10) and chip.status()["detail"] & 0x20, "watchdog reset kept as a fault")
        chip.power_on()
        check(off(), "power cycle")
        check(chip.run(8, lambda: chip.enable == (1, 1)), "normal start after the power cycle")

    if part in ("all", "bus"):
        chip.run(4)
        chip.serial(b"U-Boot 2026\n" * 100)
        chip.run(0.05)
        s = chip.status()
        check(s["next"] == 1200 % 1024 and bytes(chip.uc.mem_read(s["console"], 12)) in b"U-Boot 2026\n" * 2, "characters of the module console")
        card.set("holds_bus", 1, 2)
        check(chip.run(4, lambda: not chip.bits >> 5 & 1), "a module holds the bus: it gets a reset")
        check(chip.run(1, lambda: chip.bits >> 5 & 1) and not card.get("holds_bus", 2), "the bus is free again")
        chip.run(3)
        check(chip.status()["state"] == "RUN_AB", "the other modules did not stop")
        check(chip.enable == (1, 1), "both branches on")
        chip.pc = struct.unpack_from("<I", chip.flash, 3 * 4)[0]        # the vector of the hard fault
        chip.in_fault = True
        chip.run(TICK)
        check(off(), "hard fault: both branches off at once")
        check(reset_within(0.6) and off(), "then the watchdog resets the controller")
        chip.run(1.5)
        check(fault(10), "kept as a fault")
        card.set("sense", 3)
        chip.power_on()
        chip.run(2)
        check(off() and chip.status()["state"] == "CABLE", "no cable: the card waits")
    print("EMULATOR TEST PASSED")


if __name__ == "__main__":
    try:
        main()
    except Stop as e:
        sys.exit(f"FAILED: {e}")
