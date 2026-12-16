"""Pruebas sin hardware: paquetes contra las capturas reales, validación y ciclo de modos.

Ejecutar desde la raíz del proyecto:
    python3 -m unittest discover -s tests -v
"""
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src", "msi-kbd-rgb.py")
FIXTURE = os.path.join(HERE, "captured_packets.tsv")


def load_module(state_dir):
    os.environ["STATE_DIRECTORY"] = state_dir
    spec = importlib.util.spec_from_file_location("msi_kbd_rgb", SRC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_captures():
    """{(prefijo de captura, frame): paquete} desde tests/captured_packets.tsv."""
    caps = {}
    with open(FIXTURE) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            name, frame, data = line.rstrip("\n").split("\t")
            caps[(name[:2], int(frame))] = bytes.fromhex(data)
    return caps


# Modo correspondiente a cada paquete, según el nombre de la captura y el orden de los
# cambios realizados en MSI Center.
EXPECTED_MODES = {}
for color, start in (("red", 1), ("green", 6), ("blue", 11)):
    for i, level in enumerate((5, 4, 3, 2, 1)):
        EXPECTED_MODES[(f"{start + i:02d}", 13)] = ("steady", color, level)
EXPECTED_MODES[("16", 13)] = ("off",)
for i, level in enumerate((5, 4, 3, 2, 1)):
    EXPECTED_MODES[("17", 13 + 2 * i)] = ("steady", "white", level)
frame = 13
for color in ("white", "red", "green", "blue"):
    for speed in (2, 1, 0):
        EXPECTED_MODES[("18", frame)] = ("breathing", color, speed)
        frame += 2
EXPECTED_MODES[("19", 19)] = ("breathing-cycle",)
EXPECTED_MODES[("19", 21)] = ("rainbow",)


class CapturedPacketTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = load_module(self.tmp.name)
        self.caps = load_captures()

    def tearDown(self):
        self.tmp.cleanup()

    def test_fixture_complete(self):
        self.assertEqual(len(self.caps), 38)

    def test_every_mode_matches_capture_byte_for_byte(self):
        for key, mode in EXPECTED_MODES.items():
            with self.subTest(captura=key, modo=mode):
                self.assertEqual(self.m.build(mode).hex(), self.caps[key].hex())

    def test_all_packets_are_64_bytes_report_2(self):
        for pkt in self.caps.values():
            self.assertEqual(len(pkt), 64)
            self.assertEqual(pkt[0], 0x02)

    def test_every_cycle_entry_is_captured(self):
        captured = set(self.caps.values())
        for mode in self.m.CYCLE:
            with self.subTest(modo=mode):
                self.assertIn(self.m.build(mode), captured)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = load_module(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rejects_uncaptured_values(self):
        for bad in [("steady", "purple", 5), ("steady", "red", 9), ("breathing", "red", 3),
                    ("rainbow", 2), ("strobe",), ("steady", "red"), ()]:
            with self.subTest(modo=bad), self.assertRaises(ValueError):
                self.m.validate(bad)

    def test_accepts_text_arguments(self):
        self.assertEqual(self.m.validate(["steady", "red", "3"]), ("steady", "red", 3))
        self.assertEqual(self.m.validate(["breathing", "blue", "0"]), ("breathing", "blue", 0))

    def test_cli_arguments(self):
        self.assertEqual(self.m.mode_from_args(["set", "red"]), ("steady", "red", 5))
        self.assertEqual(self.m.mode_from_args(["breathe", "green"]), ("breathing", "green", 2))
        self.assertEqual(self.m.mode_from_args(["rainbow"]), ("rainbow",))
        self.assertIsNone(self.m.mode_from_args(["algo"]))

    def test_cli_rejects_extra_arguments(self):
        for args in (["rainbow", "2"], ["off", "x"], ["set", "red", "3", "9"], ["breathe", "red", "1", "x"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.m.validate(self.m.mode_from_args(args))


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = load_module(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write_state(self, text):
        with open(self.m.STATE_FILE, "w") as f:
            f.write(text)

    def test_default_state(self):
        self.assertEqual(self.m.load_state(), self.m.DEFAULT)

    def test_roundtrip(self):
        for mode in [("off",), ("steady", "red", 3), ("breathing", "blue", 1), ("rainbow",)]:
            self.m.save_state(mode)
            self.assertEqual(self.m.load_state(), mode)

    def test_corrupt_state_falls_back_to_default(self):
        self.write_state("basura\n")
        self.assertEqual(self.m.load_state(), self.m.DEFAULT)

    def test_full_cycle_wraps_around(self):
        seen = []
        for _ in range(len(self.m.CYCLE) + 1):
            mode = self.m.next_mode()
            self.m.save_state(mode)
            seen.append(mode)
        self.assertEqual(seen[-1], seen[0])
        self.assertEqual(set(seen), {self.m.validate(m) for m in self.m.CYCLE})


if __name__ == "__main__":
    unittest.main()
