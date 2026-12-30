<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Firmware

**Only the local fan interlock logic is implemented.** There is no flashable image. The [controller specification](../docs/mcu_pinout_a4.md) lists all 48 pins of the STM32G030C8T6, the startup sequence and the required fault tests. Fabrication remains on hold.

Read PB14 and PB15 in SENSE0, SENSE1 order. Block both eFuses on `11`. The `01` and `10` codes allow only 150 W and 225 W respectively at startup. Verify software configuration before increasing the load. Both fans depend on branch A. In fan mode, require both tachometers before enabling B and shut B down if A or cooling fails. The board also has a hardware shutdown, but it does not latch: the firmware must. A full-speed PWM request does not guarantee airflow during reset.

## Cooling guard

Call [cooling_step](cooling_guard.h) from the power sequencer. Sample both tach inputs independently. Clear pulse history before each spin-up and expire stale pulses. The healthy flag must include rail and cable faults, temperature limits and freshness of required sensors for the current stage. Never use a fixed true input. Set a bounded spin-up deadline from measured cold starts. Poll faster than the validated fault response time.

A permit is necessary but never sufficient to power a branch. Apply the separate cable, power and reset delays in the [sequence](../docs/mcu_pinout_a4.md). On a trip inhibit B, assert resets and disable A. Preserve the fault across watchdog resets and require manual recovery. The host test has no GPIO, drivers or watchdog implementation.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic firmware/test_cooling_guard.c -o /tmp/torus-guard
/tmp/torus-guard
```

## Licence: MIT

Everything in this folder, apart from this page, is under the [MIT licence](LICENSE). In plain words:

- **You may** use, copy, change, publish and sell the firmware, alone or inside a closed product.
- **You must** keep the copyright line and the licence text in all copies.
- **No warranty.** You use it at your own risk.

Put this at the top of every new source file:

```c
// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
```

Libraries from others, for example the ST drivers, keep their own licence. Put each one in its own folder together with its licence text. Do not add GPL code, because it would change the terms for the whole firmware image.
