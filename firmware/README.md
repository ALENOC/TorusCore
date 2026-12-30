<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Firmware

**No firmware is implemented yet.** The [controller specification](../docs/mcu_pinout_a4.md) lists all 48 pins of the STM32G030C8T6, the startup sequence and the required fault tests. Fabrication remains on hold.

Read PB14 and PB15 in SENSE0, SENSE1 order. Block both eFuses on `11`. The `01` and `10` codes allow only 150 W and 225 W respectively at startup. Verify software configuration before increasing the load. Both fans depend on branch A. In fan mode, require both tachometers before enabling B and shut B down if A or cooling fails. The board also has a hardware shutdown, but it does not latch: the firmware must. A full-speed PWM request does not guarantee airflow during reset.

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
