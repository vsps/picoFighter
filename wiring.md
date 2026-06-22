# Qanba Gravity KS RGB + Pico 2 W — Build Notes

## Hardware

- **Microcontroller:** Raspberry Pi Pico 2 W
- **Buttons:** Qanba Gravity KS RGB 24mm (x16, using 2x 12-button harness sets)
- **Switch:** Omron momentary (inside each button) — no polarity, 2 spade terminals
- **LED:** RGB LED IC inside button body, WS2812-compatible, 4-pin JST connector

---

## Button Connector Pinout

### LED Harness (from instruction sheet)
| Wire   | Function |
|--------|----------|
| Red    | 5V       |
| Yellow | Signal (DIN) |
| Black  | GND      |

- 4-pin JST on button socket (DIN / 5V / GND / DOUT)
- Inter-button cables: 3-pin one end, 4-pin other — daisy-chain signal + power through the chain
- Harness start has Dupont female breakout for controller connection

### Switch (Omron spades)
- **COM** → GND (common ground rail)
- **NO** → GPIO pin (normally open, active low with pull-up)
- NC terminal — leave unconnected

---

## Pico 2 W Wiring

### LED Chain
| Harness Wire | Pico 2 W Pin     |
|-------------|-----------------|
| Red (5V)    | Pin 40 (VBUS)   |
| Black (GND) | Pin 38 (GND)    |
| Yellow (DIN)| Pin 1 (GP0)     |

- Connect from **Harness 1 start** only
- Harness 1 → buttons 1–12, Harness 2 → buttons 13–16
- Join harnesses: cut JST off end of Harness 1, strip wires, solder red/black/yellow to Harness 2 start (all 3 wires — power does not pass through button PCBs)

### Switches (GP pin mapping)
| Button | GP Pin |
|--------|--------|
| 1      | GP1    |
| 2      | GP2    |
| 3      | GP3    |
| 4      | GP4    |
| 5      | GP5    |
| 6      | GP6    |
| 7      | GP7    |
| 8      | GP8    |
| 9      | GP9    |
| 10     | GP10   |
| 11     | GP11   |
| 12+    | GP12+  |

- All COM spades → common ground rail → single GND pin on Pico
- Pull-up in software (`digitalio.Pull.UP`) — button reads `False` when pressed

---

## Software

- **Platform:** CircuitPython on Pico 2 W
- **Libraries required:** `neopixel.mpy`, `adafruit_pixelbuf.mpy` (in `/lib` folder)
- **Entry point:** `code.py` on root of CIRCUITPY drive
- **LED data pin:** GP0
- **Button pins:** GP1–GP11 (11 buttons wired so far)
