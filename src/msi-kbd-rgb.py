#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""msi-kbd-rgb: retroiluminación RGB del teclado MSI (MysticLight MS-1563, USB 1462:1563).

Uso (como root):
  msi-kbd-rgb next                  pasa al siguiente modo del ciclo (lo que hace Fn+F8)
  msi-kbd-rgb restore               vuelve a aplicar el último modo guardado
  msi-kbd-rgb off                   apaga
  msi-kbd-rgb set COLOR [1-5]       color fijo (5 = máximo brillo)
  msi-kbd-rgb breathe COLOR [0-2]   respiración de un color (2 = más rápido)
  msi-kbd-rgb breathing-cycle       respiración que recorre 7 colores
  msi-kbd-rgb rainbow               cambio de color continuo, arco iris ("Color Shift")
  msi-kbd-rgb status                muestra el modo guardado
  msi-kbd-rgb daemon                escucha Fn+F8 (lo usa el servicio systemd)
  msi-kbd-rgb --version
COLOR: white | red | green | blue
Opciones: --dry-run (muestra el paquete sin enviarlo), --retries N

Solo se envían combinaciones presentes en las capturas USB de MSI Center
(OpenRGB #2289). Ver docs/protocolo.md.
"""
import fcntl
import glob
import os
import struct
import sys
import time

VERSION = "0.2.0"

# Orden del ciclo de Fn+F8. Modos posibles:
#   ("off",)  ("steady", COLOR, 1-5)  ("breathing", COLOR, 0-2)
#   ("breathing-cycle",)  ("rainbow",)
CYCLE = [
    ("off",),
    ("steady", "white", 5),
    ("steady", "red", 5),
    ("steady", "green", 5),
    ("steady", "blue", 5),
    ("rainbow",),
    ("breathing-cycle",),
]
DEFAULT = ("steady", "white", 5)
KBD_NAME = "AT Translated Set 2 keyboard"
KEY_CODE = 228                    # KEY_KBDILLUMTOGGLE (Fn+F8, scancode 0x8e vía hwdb)
STATE_DIR = os.environ.get("STATE_DIRECTORY", "/var/lib/msi-kbd-rgb")

STATE_FILE = os.path.join(STATE_DIR, "state")
VID_PID = "0003:00001462:00001563"
# Descriptor HID del MS-1563. Si el dispositivo no coincide byte a byte, no se envía nada.
EXPECTED_DESC = bytes.fromhex(
    "06ff000901a10185010901150025017508953fb1828501090191828502090215"
    "0025017508953fb18285030903150025017508953f9182850309038182850409"
    "041500250175089501b182850409049182850509051500250175018182090575"
    "01b1827507818385057507b18385060906150025017501818209067501b18275"
    "07818385067507b18385070907150026ff007508818285070907b182c0"
)
# Report ID 2, 64 bytes. Estructura (ver docs/protocolo.md):
#   [2] modo  [3] velocidad  [4] brillo  [5] cantidad de colores  [6:27] 7 colores RGB
TEMPLATE = bytes.fromhex(
    "020000000a010000ffff5000ffff0000ff000000ff9600ffff00ff00" + "00" * 36
)
# Paquetes completos de la captura 19 (All-Modes).
CAPTURED = {
    "breathing-cycle": bytes.fromhex(
        "020002020a07ffffffff0000ffff0000ff0000ffff0000ffff00ff00" + "00" * 36),
    "rainbow": bytes.fromhex(
        "020005020a07ff0000ff5000ffff0000ff000000ff9600ffff00ff00" + "00" * 36),
}
MODE_OFF, MODE_STEADY, MODE_BREATHING = 0x00, 0x01, 0x02
LEVELS = {1: 0x02, 2: 0x04, 3: 0x06, 4: 0x08, 5: 0x0A}
SPEEDS = (0, 1, 2)
COLORS = {
    "white": (0xFF, 0xFF, 0xFF),
    "red": (0xFF, 0x00, 0x00),
    "green": (0x00, 0xFF, 0x00),
    "blue": (0x00, 0x00, 0xFF),
}
EV_KEY = 1
EVENT_FMT = "llHHi"               # struct input_event
EVENT_SIZE = struct.calcsize(EVENT_FMT)


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def hidiocsfeature(length):
    # _IOC(_IOC_READ|_IOC_WRITE, 'H', 0x06, len)
    return (3 << 30) | (length << 16) | (ord("H") << 8) | 0x06


def find_hidraw():
    """Devuelve /dev/hidrawN del MS-1563, o None si no está conectado."""
    for dev in glob.glob("/sys/bus/hid/devices/*"):
        try:
            with open(os.path.join(dev, "uevent")) as f:
                if f"HID_ID={VID_PID}" not in f.read():
                    continue
            with open(os.path.join(dev, "report_descriptor"), "rb") as f:
                if f.read() != EXPECTED_DESC:
                    sys.exit(f"{dev}: el descriptor HID no coincide con el MS-1563 capturado; no se envía nada")
            nodes = os.listdir(os.path.join(dev, "hidraw"))
        except OSError:
            continue
        if nodes:
            return "/dev/" + nodes[0]
    return None


def validate(mode):
    """Normaliza un modo y rechaza combinaciones no capturadas."""
    mode = tuple(mode)
    if not mode:
        raise ValueError("modo vacío")
    name, args = mode[0], mode[1:]
    try:
        if name == "off" and not args:
            return ("off",)
        if name in CAPTURED and not args:
            return (name,)
        if name == "steady" and len(args) == 2 and args[0] in COLORS and int(args[1]) in LEVELS:
            return ("steady", args[0], int(args[1]))
        if name == "breathing" and len(args) == 2 and args[0] in COLORS and int(args[1]) in SPEEDS:
            return ("breathing", args[0], int(args[1]))
    except (TypeError, ValueError):
        pass
    raise ValueError(f"modo inválido: {' '.join(map(str, mode))}")


def build(mode):
    mode = validate(mode)
    name = mode[0]
    if name in CAPTURED:
        return CAPTURED[name]
    pkt = bytearray(TEMPLATE)
    if name == "off":
        pkt[2] = MODE_OFF
    elif name == "steady":
        pkt[2] = MODE_STEADY
        pkt[4] = LEVELS[mode[2]]
        pkt[6:9] = bytes(COLORS[mode[1]])
    elif name == "breathing":
        pkt[2] = MODE_BREATHING
        pkt[3] = mode[2]
        pkt[6:9] = bytes(COLORS[mode[1]])
    return bytes(pkt)


def send(mode, retries=1, dry_run=False):
    pkt = build(mode)
    for attempt in range(max(1, retries)):
        path = find_hidraw()
        if path and dry_run:
            print(path, pkt.hex())
            return True
        if path:
            try:
                with open(path, "rb+", buffering=0) as f:
                    fcntl.ioctl(f, hidiocsfeature(len(pkt)), pkt)
                return True
            except OSError as e:
                log(f"error al escribir en {path}: {e}")
        if attempt + 1 < retries:
            time.sleep(1)
    log("no se encontró el controlador MysticLight 1462:1563")
    return False


def format_mode(mode):
    return " ".join(str(x) for x in mode)


def parse_mode(text):
    return validate(text.split())


def load_state():
    try:
        with open(STATE_FILE) as f:
            return parse_mode(f.read())
    except (OSError, ValueError):
        return DEFAULT


def save_state(mode):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        f.write(format_mode(mode) + "\n")
    os.replace(tmp, STATE_FILE)


def apply(mode, retries=1, dry_run=False):
    mode = validate(mode)
    ok = send(mode, retries=retries, dry_run=dry_run)
    if ok and not dry_run:
        save_state(mode)
    return ok


def next_mode():
    current = load_state()
    cycle = [validate(m) for m in CYCLE]
    i = cycle.index(current) if current in cycle else -1
    return cycle[(i + 1) % len(cycle)]


def find_keyboard():
    for d in sorted(glob.glob("/sys/class/input/event*")):
        try:
            with open(os.path.join(d, "device", "name")) as f:
                if f.read().strip() == KBD_NAME:
                    return "/dev/input/" + os.path.basename(d)
        except OSError:
            continue
    return None


def daemon():
    # Solo se procesa KEY_CODE; el resto de los eventos se descarta.
    apply(load_state(), retries=15)
    while True:
        path = find_keyboard()
        if not path:
            time.sleep(2)
            continue
        try:
            with open(path, "rb", buffering=0) as f:
                while True:
                    data = f.read(EVENT_SIZE)
                    if not data or len(data) < EVENT_SIZE:
                        break
                    _, _, typ, code, value = struct.unpack(EVENT_FMT, data)
                    if typ == EV_KEY and code == KEY_CODE and value == 1:
                        apply(next_mode(), retries=3)
        except OSError as e:
            log(f"teclado no disponible ({e}); reintentando")
            time.sleep(2)


def mode_from_args(args):
    """Convierte los argumentos de la línea de comandos en un modo."""
    # Los argumentos sobrantes se conservan para que validate() los rechace.
    cmd, rest = args[0], args[1:]
    if cmd == "off" or cmd in CAPTURED:
        return (cmd, *rest)
    if cmd == "set" and rest:
        return ("steady", rest[0], rest[1] if len(rest) > 1 else 5, *rest[2:])
    if cmd == "breathe" and rest:
        return ("breathing", rest[0], rest[1] if len(rest) > 1 else 2, *rest[2:])
    return None


def main(argv):
    dry_run = "--dry-run" in argv
    retries = 1
    if "--retries" in argv:
        retries = int(argv[argv.index("--retries") + 1])
    args = [a for i, a in enumerate(argv)
            if a != "--dry-run" and a != "--retries" and (i == 0 or argv[i - 1] != "--retries")]
    if not args:
        sys.exit(__doc__)
    cmd = args[0]
    if cmd in ("--version", "version"):
        print(VERSION)
    elif cmd == "daemon":
        daemon()
    elif cmd == "status":
        print(format_mode(load_state()))
    elif cmd == "next":
        sys.exit(0 if apply(next_mode(), retries, dry_run) else 1)
    elif cmd == "restore":
        sys.exit(0 if apply(load_state(), retries, dry_run) else 1)
    else:
        mode = mode_from_args(args)
        if mode is None:
            sys.exit(__doc__)
        try:
            mode = validate(mode)
        except ValueError as e:
            sys.exit(f"{e}. Colores: {', '.join(COLORS)}; brillo: 1-5; velocidad: 0-2")
        sys.exit(0 if apply(mode, retries, dry_run) else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
