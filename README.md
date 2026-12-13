# Hood automation

Makes a central-ventilation kitchen hood (Eico Lausanne 60 W CV: a valve, no motor) follow the hob through Home Assistant: the hob starts cooking → valve and light on; hob off for 5 minutes → both off.

- ESP32-H2 SuperMini running ESPHome over Thread, in a small magnetic case outside the hood's steel body
- A pass-through adapter at the hood's 2×5 ribbon joint, between the touch panel and the relay box: PhotoMOS relays pull the valve and light relay lines low alongside the panel, and optocouplers watch what the panel itself switches
- The touch panel keeps working as from the factory. A dead or unplugged ESP leaves the hood untouched, and a press on the panel always takes over from the automation
- Two through-hole boards, hand-soldered

## Layout

| Path | What |
|---|---|
| `hardware/hood-adapter/` | KiCad project: the adapter at the ribbon joint (80 × 51 mm) |
| `hardware/esp-carrier/` | KiCad project: carrier for the SuperMini (53 × 32 mm) |
| `case/` | Fusion scripts and STLs: ESP case (`build_case.py`), adapter tray, magnetic cable clip, magnet test block |
| `firmware/` | ESPHome package |
| `homeassistant/` | The automation that ties the hob to the hood |

## How it connects

```
touch panel ── 2×5 ribbon ── [hood adapter] ── 2×5 ribbon ── relay box
                                   │
                              JST-XH 5 (straight, pin 1 → 1)
                                   │
                            [ESP carrier] ── USB-C 5 V
```

The ribbon's relay lines: 1 = ventilation relay, 2 = valve, 4 = light, 9 = ground. Key B on the panel pulls 1 and 2, key A pulls 4. The adapter pulls the same lines through PhotoMOS relays (each behind a 1N5819, with a 1N4148 clamp) and senses the panel side of lines 1 and 4 with PC817s.

JST pinout (adapter J3 ↔ carrier J1): 1 GND · 2 valve drive (GPIO10) · 3 light drive (GPIO11) · 4 panel B (GPIO4) · 5 panel A (GPIO5).

The hood's own changeover relay still tells the ventilation unit that the hood is on. On the Lausanne the colours are **red = C, yellow = NO, white = NC**: use red and yellow and leave white unused. Other hoods use other colours for the same functions. Check that the two wires read the unit's control voltage (about 24 V) with the hood off and about 0 V with it on.

## Firmware

`firmware/kitchen-hood.yaml` is an ESPHome package (ESPHome 2026.10.0 or newer). The ESPHome dashboard has a small device file that pulls it from GitHub, so changes pushed to `main` reach the device the next time you press **Install** there.

1. In the dashboard's **Secrets**, add `thread_tlv` and `kitchen_hood__api_encryption_key` (`openssl rand -base64 32`; it also encrypts OTA). `firmware/secrets.example.yaml` explains how to get the Thread TLV with an Apple border router.
2. Create a new device, skip the Wi-Fi questions, and replace its YAML with:

   ```yaml
   substitutions:
     name: kitchen-hood
     friendly_name: Emhætte
     api_key: !secret kitchen_hood__api_encryption_key
     thread_tlv: !secret thread_tlv

   packages:
     kitchen_hood:
       url: https://github.com/Kostecki/hood-automation
       files: [firmware/kitchen-hood.yaml]
       ref: main
       refresh: 0s # fetch the latest main on every build
   ```

3. Flash the SuperMini over its own USB-C: **Install → Plug into this computer** (Chrome or Edge). If the port doesn't show up, hold BOOT while plugging it in.
4. It joins the Thread network as a router and Home Assistant discovers it. Later updates: **Install → Wirelessly**.

Entities:
- **Extractor** and **Light**: switches. On = the function is on, whether the panel or the ESP switched it. Turning one off only releases the ESP's hold: it never switches off something the panel switched on.
- **Extractor** and **Light** (diagnostic sensors, `sensor.kitchen_hood_extractor` and `sensor.kitchen_hood_light`): who has the function now, `Off`, `Panel` or `Automation`.
- **Panel valve** and **Panel light** (diagnostic): what the panel itself has switched on.

A hold is released after 4 hours at the latest (`max_hold_ms`), in case Home Assistant never sends the off.

## Home Assistant

`homeassistant/extractor-follows-hob.yaml` turns both switches on when the hob starts heating (Home Connect operation state `Run`) and off 5 minutes after it's switched off (`Inactive`). It expects the entity IDs `switch.kitchen_hood_extractor` and `switch.kitchen_hood_light`: with a Danish friendly name, rename the entities after adoption.

## Order files

```sh
KICAD_CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
for b in hood-adapter esp-carrier; do
  d=hardware/$b
  $KICAD_CLI pcb drc --schematic-parity --severity-all --exit-code-violations $d/$b.kicad_pcb
  mkdir -p $d/fab
  $KICAD_CLI pcb export gerbers -o $d/fab/ $d/$b.kicad_pcb
  $KICAD_CLI pcb export drill --generate-map -o $d/fab/ $d/$b.kicad_pcb
  (cd $d/fab && zip -q ../$b-gerbers.zip *)
done
```

Upload each `hardware/<board>/<board>-gerbers.zip` to JLCPCB as its own PCB: 2 layers, 1.6 mm, no assembly.

## Case

The case scripts run inside Autodesk Fusion (Scripts and Add-Ins, or the Fusion MCP) and rebuild their components in the active design. Print in PETG with 0.2 mm layers.

- `case-base.stl` and `case-lid.stl`: the ESP case, 57.6 × 36.6 × 19.8 mm, with a snap lid. Two 10 × 10 × 2.95 mm magnets are printed into the floor: add a pause on the 3.80 mm layer in the slicer, drop the magnets into their pockets, and resume. No glue and no supports.
- `adapter-tray.stl`: an open tray for the adapter board, held on two posts by M3 heat-set inserts and M3 × 6 screws. Its flat bottom is taped in place.
- `cable-clip.stl`: a magnetic clip for the JST cable, held by a cable tie. The magnet presses into an open pocket in the bottom.
- `magnet-test.stl`: a small block to test the magnet's fit before a full print.
