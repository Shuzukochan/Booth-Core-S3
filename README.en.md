<h1 align="center">Booth-Core-S3</h1>

<p align="center">
  <a href="README.md">Tiếng Việt</a> · <b>English</b>
</p>

<p align="center">
  <b>Main controller board for the Paradise.booth photobooth</b><br>
  ESP32-S3 · DWIN display · lit push buttons · four 12 V outputs · USB link to the host computer
</p>

<p align="center">
  <img src="https://img.shields.io/badge/MCU-ESP32--S3-E7352C?logo=espressif&logoColor=white" alt="ESP32-S3">
  <img src="https://img.shields.io/badge/Supply-12%20V%20DC-F9A825" alt="12 V">
  <img src="https://img.shields.io/badge/Size-95%20%C3%97%2080%20mm-555555" alt="95 x 80 mm">
  <img src="https://img.shields.io/badge/Design-KiCad%2010-314CB0?logo=kicad&logoColor=white" alt="KiCad 10">
  <img src="https://img.shields.io/badge/Version-v1.3-orange" alt="v1.3">
  <img src="https://img.shields.io/badge/License-CERN--OHL--P--2.0-green" alt="CERN-OHL-P-2.0">
</p>

<p align="center">
  <img src="docs/Booth-Core-S3_front.png" width="90%" alt="Booth-Core-S3">
</p>

---

## Overview

**Booth-Core-S3** sits inside the photobooth cabinet, between the **computer running the photo software** and the devices on the cabinet. It receives commands over USB and:

- shows the **QR code** and status on a **4-inch DWIN display**,
- reads the two mode buttons **COLOR / B&W** and sends them to the computer as **USB key presses**,
- drives the **button lamps**, the **countdown lamp** and the **photo-slot indicator**.

Every connector is a **pluggable terminal block** on the board edge, so devices can be installed or replaced without soldering.

## Features

- 🧠 **Plug-in ESP32-S3** — uses the common ESP32-S3-DevKitC-1, easy to replace and reflash.
- 🖥️ **DWIN display port** — 12 V supply and UART, with 5 V → 3.3 V level shifting on the display's TX line.
- 🔘 **Two button inputs** — pull-ups, RC filtering and clamp diodes, robust against long cabinet wiring.
- 💡 **Four 12 V outputs** — MOSFET switched, up to **~1 A per channel**, for button lamps, countdown lamp and slot indicator.
- 🛡️ **Protected power input** — 2.5 A resettable fuse, reverse-polarity and overvoltage protection.
- 🔌 **One USB cable to the computer** — acts as both a USB keyboard and a serial command port.
- 📐 **Compact** — 95 × 80 mm with four M3 mounting holes.

## Specifications

| Parameter | Value |
|---|---|
| Microcontroller | ESP32-S3-DevKitC-1 **N16R8** (16 MB flash, 8 MB PSRAM) on two header rows |
| Supply | **12 V DC** |
| Input protection | 2.5 A polyfuse · SS54 Schottky reverse protection · SMAJ18A TVS |
| Outputs | 4 × 12 V low-side AO3400A MOSFET, ~1 A per channel |
| Inputs | 2 push buttons (contact to GND) |
| Display | DWIN DMG48480T040_01W (4", 480 × 480), TTL UART |
| Host link | USB (native USB of the ESP32-S3) |
| Connectors | Pluggable terminal blocks, 3.81 mm and 5.08 mm |
| PCB | 95 × 80 mm, 2 layers, 1.6 mm |
| Mounting | 4 × M3 |

## Block diagram

```mermaid
flowchart LR
    PSU[Cabinet 12 V supply] -->|J1| PROT[Input protection<br/>2.5 A · reverse · TVS]
    PROT --> V12((12 V))
    PC[🖥️ Computer] <-->|USB| ESP[ESP32-S3]
    ESP <-->|UART| DWIN[DWIN 4-inch display]
    V12 --> DWIN
    BTN[COLOR / B&W buttons] --> ESP
    ESP --> SW[4 × MOSFET]
    V12 --> LAMP[Button lamps · countdown · slot lamp]
    LAMP --> SW
```

## Connections

<p align="center">
  <img src="docs/Booth-Core-S3_top.png" width="70%" alt="Connector locations">
</p>

| Connector | Position | Type | Pins (as printed on the board) | Device |
|---|---|---|---|---|
| **J1** 12V IN | Bottom edge, right | 5.08 mm, 2-pin | `+12V` · `GND` | Cabinet 12 V supply |
| **J4** DWIN | Left edge, top | 3.81 mm, 4-pin | `+12V` · `GND` · `TX2` · `RX2` | DWIN display |
| **J7** BTN COLOR | Left edge, middle | 3.81 mm, 4-pin | `SW` · `GND` · `L+` · `L−` | COLOR button (switch + lamp) |
| **J8** BTN B&W | Left edge, bottom | 3.81 mm, 4-pin | `SW` · `GND` · `L+` · `L−` | B&W button (switch + lamp) |
| **J9** SLOT | Bottom edge | 3.81 mm, 2-pin | `+` · `−` | 12 V photo-slot indicator |
| **J10** COUNT | Bottom edge | 3.81 mm, 2-pin | `+` · `−` | 12 V countdown lamp |
| **ESP32-S3 kit** | Centre | 2 × 22-pin headers | — | USB port faces the right edge |

Illustrated wiring guide: [`docs/wiring_guide.html`](docs/wiring_guide.html) (download and open in a browser; Vietnamese).

## Installation

1. Mount the board in the cabinet with four M3 standoffs.
2. On the DWIN display, set the **UART2** switch to **TTL**.
3. Wire the devices to the terminals as listed in [Connections](#connections) — mind the `+` / `−` of each lamp.
4. Plug the ESP32-S3 kit into the two header rows, USB port facing the board edge.
5. Connect the kit's **USB** port to the computer, then apply 12 V to J1 — the green LED shows power.

> [!NOTE]
> The ESP32-S3 kit is powered from the computer's USB. Without USB the DWIN display is still powered, but all lamps stay off.

## Firmware pin map

| GPIO | Function | Notes |
|:---:|---|---|
| 17 | UART TX → DWIN | 115200 baud, 8N1 (DWIN default) |
| 18 | UART RX ← DWIN | Level-shifted 5 V → 3.3 V on board |
| 6 | COLOR button | LOW when pressed (pulled up to 3.3 V) |
| 7 | B&W button | LOW when pressed |
| 10 | COLOR button lamp | HIGH = on |
| 11 | B&W button lamp | HIGH = on |
| 12 | Countdown lamp | HIGH = on, blinking / PWM supported |
| 13 | Photo-slot lamp | HIGH = on |
| 19 / 20 | USB D− / D+ | Host link (native USB) |

## Images

| Top | Bottom |
|:---:|:---:|
| <img src="docs/Booth-Core-S3_top.png" width="420" alt="Top"> | <img src="docs/Booth-Core-S3_bottom.png" width="420" alt="Bottom"> |
| **Perspective** | **Assembly drawing** |
| <img src="docs/Booth-Core-S3_iso.png" width="420" alt="Perspective"> | <img src="docs/Booth-Core-S3_assembly.png" width="420" alt="Assembly drawing"> |

## Manufacturing & parts

| Document | File |
|---|---|
| Schematic | [`docs/Booth-Core-S3_schematic.pdf`](docs/Booth-Core-S3_schematic.pdf) |
| Gerber + drill files | [`fab/Booth-Core-S3_v1.3_gerber.zip`](fab/Booth-Core-S3_v1.3_gerber.zip) |
| Bill of materials | [`fab/BOM_thegioiic.csv`](fab/BOM_thegioiic.csv) |
| Pick-and-place (SMT) | [`fab/Booth-Core-S3-CPL.csv`](fab/Booth-Core-S3-CPL.csv) |
| Assembly drawing | [`docs/Booth-Core-S3_assembly.png`](docs/Booth-Core-S3_assembly.png) |

**PCB order settings:** 2 layers · 95 × 80 mm · FR-4 1.6 mm · 1 oz copper · lead-free HASL (or ENIG) · black mask, white silkscreen.

The design passes **ERC with 0 errors, DRC with 0 errors, and full schematic–PCB parity**.

## Project structure

```text
Booth-Core-S3/
├── Booth-Core-S3.kicad_pro / _sch / _pcb   # KiCad 10 project
├── Booth.kicad_sym, Booth.pretty/          # Custom library (logo)
├── docs/                                   # Images, schematic, wiring guide
├── fab/                                    # Gerber, BOM, pick-and-place
├── tools/                                  # Design and check scripts
├── PLAN.md                                 # Detailed design notes (Vietnamese)
├── DMG48480T040_01WTC.pdf                  # DWIN display datasheet
└── LICENSE
```

## License

The hardware design is released under the [CERN Open Hardware Licence v2 – Permissive](LICENSE).

The PARADISO PHOTOBOOTH logo is a trademark of Paradise.booth, and the DWIN datasheet is copyright of its manufacturer — neither is covered by this licence.
