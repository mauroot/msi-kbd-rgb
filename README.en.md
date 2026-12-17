# msi-kbd-rgb

[Español](README.md) | **English**

RGB keyboard backlight control for MSI laptops with the MysticLight MS-1563 controller
(USB `1462:1563`) on Linux, without MSI Center.

It makes **Fn+F8** work as it does on Windows: each press switches to the next mode
(off, white, red, green, blue, rainbow and breathing cycle). It works from boot, including
the text console, and restores the last mode after a reboot or resume from suspend.

## Tested hardware

| Laptop | Controller | System |
|---|---|---|
| MSI Crosshair 17 A11UDK (MS-17L2) | MysticLight MS-1563 `1462:1563` | Debian 13, kernel 6.12 |

The same controller is used in other models (Alpha 15/17, Pulse GL76, among others). The
key mapping is limited to the Crosshair 17; see [Other models](#other-models).

## How it works

```
Fn+F8 → scancode 0x8e → hwdb → KEY_KBDILLUMTOGGLE → msi-kbd-rgb → HID feature report → MS-1563
```

On Windows the key does not drive the LEDs: MSI Center receives it and sends the command
to the controller over USB. Linux has no driver for this controller, so `msi-kbd-rgb`
takes that role. The packet format is documented in
[`docs/protocolo.md`](docs/protocolo.md) (Spanish).

## Installation

Requirements: Python 3 (no external dependencies), systemd and udev.

```bash
git clone https://github.com/mauroot/msi-kbd-rgb.git
cd msi-kbd-rgb
sudo ./install.sh
```

The installer copies the program to `/usr/local/bin/msi-kbd-rgb`, the key mapping to
`/etc/udev/hwdb.d/`, the `msi-kbd-rgb.service` unit and a hook that restores the mode on
resume from suspend.

To uninstall: `sudo ./uninstall.sh`.

## Usage

```bash
sudo msi-kbd-rgb set red 3          # steady color: white | red | green | blue, brightness 1-5
sudo msi-kbd-rgb breathe blue 1     # breathing, speed 0-2
sudo msi-kbd-rgb rainbow            # continuous color shift ("Color Shift")
sudo msi-kbd-rgb breathing-cycle    # breathing through 7 colors
sudo msi-kbd-rgb off                # turn off
sudo msi-kbd-rgb next               # next mode, same as Fn+F8
sudo msi-kbd-rgb restore            # reapply the last mode
msi-kbd-rgb status                  # show the saved mode
msi-kbd-rgb set blue 5 --dry-run    # print the packet without sending it
```

### Configuring the Fn+F8 cycle

The order is defined by the `CYCLE` list in `src/msi-kbd-rgb.py`. After editing it, run
`sudo ./install.sh` again.

```python
CYCLE = [
    ("off",),
    ("steady", "white", 5),
    ("steady", "red", 5),
    ("steady", "green", 5),
    ("steady", "blue", 5),
    ("rainbow",),
    ("breathing-cycle",),
]
```

Available modes: `("off",)`, `("steady", COLOR, 1-5)`, `("breathing", COLOR, 0-2)`,
`("rainbow",)` and `("breathing-cycle",)`.

## Safety

- **Only combinations captured from MSI Center are sent.** MSI RGB controllers have
  reportedly been damaged by undocumented commands, so the program rejects any mode,
  color or value not present in the captures.
- **The HID descriptor is checked before every write.** If the device does not match the
  known MS-1563 byte for byte, nothing is sent.
- **The service runs as root** to read the keyboard and write to the HID device. It only
  handles the backlight key, has no network or `/home` access, and can only write to
  `/var/lib/msi-kbd-rgb`.

This software comes with no warranty; see [`LICENSE`](LICENSE).

## Limitations

- Available colors: white, red, green and blue. Arbitrary colors and rainbow speed
  require new captures; see [`docs/agregar-modos.md`](docs/agregar-modos.md) (Spanish).
- No per-zone control.
- Since Fn+F8 is mapped to `KEY_KBDILLUMTOGGLE`, some desktop environments may show a
  keyboard brightness notification.

## Other models

To use it on another model with the same controller:

1. Confirm the controller: `lsusb | grep 1462:1563`.
2. Find the scancode of the backlight key with `sudo evtest` (`MSC_SCAN` field).
3. Adjust the model pattern (`pn...`) and the scancode in
   `system/90-msi-crosshair17-kbd.hwdb`.

Reports from other tested models are welcome.

## Development

```bash
python3 -m unittest discover -s tests -v
```

The tests do not need the hardware: they compare every mode against the real packets
from the captures (`tests/captured_packets.tsv`).

```
src/       program (command line and service)
system/    hwdb rule, systemd unit and suspend hook
docs/      protocol, design notes and guide for adding modes (Spanish)
tests/     unit tests
```

## Credits

- MS-1563 USB captures: [OpenRGB, issue #2289](https://gitlab.com/CalcProgrammer1/OpenRGB/-/issues/2289).
- Feature report method and base packet template:
  [Teftelka24/msi-kbd-backlight-linux](https://github.com/Teftelka24/msi-kbd-backlight-linux) (GPL-2.0).

## License

[GPL-2.0](LICENSE).
