# SPDX-FileCopyrightText: 2026 ALENOC
# SPDX-License-Identifier: MIT
#
#   make            image for the controller: build/torus_a4.elf, .bin and .hex
#   make test       tests on the PC
#   make emulate    runs the real image in an emulator (needs: pip install unicorn)

CROSS ?= arm-none-eabi-
CC_PC ?= cc
OUT ?= build

WARN = -std=c11 -Wall -Wextra -Werror -Wshadow
TARGET = -mcpu=cortex-m0plus -mthumb -Os -g -ffreestanding -ffunction-sections -fdata-sections \
         -fno-common -fstack-usage -ffile-prefix-map=$(CURDIR)=.
LINK = -nostdlib -Wl,--gc-sections -Wl,-T,src/stm32g030c8.ld -Wl,-Map,$(OUT)/torus_a4.map
SOURCES = src/startup.c src/main.c src/control.c src/bus.c src/hal.c
HEADERS = $(wildcard src/*.h) cooling_guard.h
CHECKS = -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

all: $(OUT)/torus_a4.hex $(OUT)/torus_a4.bin

$(OUT)/torus_a4.elf: $(SOURCES) $(HEADERS) src/stm32g030c8.ld Makefile
	@mkdir -p $(OUT)
	$(CROSS)gcc $(WARN) $(TARGET) $(SOURCES) $(LINK) -lgcc -o $@
	$(CROSS)size $@

$(OUT)/%.hex: $(OUT)/%.elf
	$(CROSS)objcopy -O ihex $< $@

$(OUT)/%.bin: $(OUT)/%.elf
	$(CROSS)objcopy -O binary $< $@

test: $(OUT)/test_cooling_guard $(OUT)/test_control
	$(OUT)/test_cooling_guard
	$(OUT)/test_control
	python3 test/test_tools.py

$(OUT)/test_cooling_guard: test/test_cooling_guard.c cooling_guard.h
	@mkdir -p $(OUT)
	$(CC_PC) $(WARN) -pedantic $(CHECKS) $< -o $@

$(OUT)/test_control: test/test_control.c test/card.c test/card.h src/control.c src/bus.c $(HEADERS)
	@mkdir -p $(OUT)
	$(CC_PC) $(WARN) -pedantic $(CHECKS) test/test_control.c test/card.c src/control.c src/bus.c -lm -o $@

$(OUT)/card.so: test/card_pins.c test/card.c test/card.h $(HEADERS)
	@mkdir -p $(OUT)
	$(CC_PC) $(WARN) -pedantic -O2 -shared -fPIC test/card_pins.c test/card.c -lm -o $@

emulate: $(OUT)/torus_a4.elf $(OUT)/card.so
	python3 test/emulate.py $(OUT)/torus_a4.elf $(OUT)/card.so

clean:
	rm -rf $(OUT)

.PHONY: all test emulate clean
