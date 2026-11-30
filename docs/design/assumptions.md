[Home](../index.md) › Design › Assumptions
[← Changing the ribs](changing-ribs.md) · [↑ Docs home](../index.md) · [Dependencies →](../develop/dependencies.md)

# Assumptions to verify on your build

The case uses these values. Measure your parts. If a value is different, change the listed parameter.

| Assumption | Value used | If different |
|---|---|---|
| PCB thickness | 1.6 mm | `pcb_t` |
| Hot-swap socket height | 1.85 mm | `Envelope.socket` in `tools/case_design.py`, then `make data stl` |
| TH diode (DO-35) lying flat | 2.3 mm | `Envelope.diode` |
| Encoder roller below the PCB | ≤ 4.0 mm | `Envelope.encoder` |
| MCU header pins below the PCB | ≤ 2.0 mm (trim) | `Envelope.mcu_pins` |

Then regenerate the outputs, see [Regenerate](../develop/regenerate.md).

---

[← Changing the ribs](changing-ribs.md) · [↑ Docs home](../index.md) · [Dependencies →](../develop/dependencies.md)
