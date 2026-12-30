<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Firmware

Code for the STM32G030C8T6 controller on the card: power sequence, fan control, temperature and voltage monitoring. **There is no code here yet.** The pins and the power sequence are described in [mcu_pinout_a4.md](../docs/mcu_pinout_a4.md).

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
