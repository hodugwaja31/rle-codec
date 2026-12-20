import io
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rle import CHUNK, MAGIC, compress, decompress


def encode(data):
    output = io.BytesIO()
    compress(io.BytesIO(data), output)
    return output.getvalue()


def decode(data, limit=None):
    output = io.BytesIO()
    decompress(io.BytesIO(data), output, max_output=limit)
    return output.getvalue()


class CodecTest(unittest.TestCase):
    def test_known_vector(self):
        self.assertEqual(encode(b"AAABB"), b"RLE1\x03A\x02B")

    def test_empty(self):
        self.assertEqual(encode(b""), MAGIC)
        self.assertEqual(decode(MAGIC, 0), b"")

    def test_long_run(self):
        self.assertEqual(encode(b"A" * 256), MAGIC + bytes((255, 65, 1, 65)))

    def test_round_trips(self):
        rng = random.Random(42)
        cases = [bytes(range(256)), "한글🙂".encode(), rng.randbytes(2 * CHUNK),
                 b"X" * (2 * CHUNK + 3), b"AB" * CHUNK]
        for data in cases:
            with self.subTest(size=len(data)):
                self.assertEqual(decode(encode(data)), data)

    def test_malformed(self):
        for data in (b"", b"RLE2", MAGIC + b"\x01", MAGIC + b"\x00A"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                decode(data)

    def test_output_limit(self):
        self.assertEqual(decode(encode(b"B" * 100), 100), b"B" * 100)
        with self.assertRaises(ValueError):
            decode(encode(b"B" * 100), 99)


class CLITest(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(Path(__file__).with_name("rle.py")), *map(str, args)],
            capture_output=True, check=False,
        )

    def test_file_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, packed, dst = [Path(tmp) / name for name in ("a.bin", "a.rle", "b.bin")]
            src.write_bytes(b"\0" * 1000 + bytes(range(256)))
            self.assertEqual(self.cli("compress", src, packed).returncode, 0)
            self.assertEqual(self.cli("decompress", packed, dst).returncode, 0)
            self.assertEqual(dst.read_bytes(), src.read_bytes())

    def test_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "a.bin"
            src.write_bytes(b"keep me")
            self.assertNotEqual(self.cli("compress", src, src).returncode, 0)
            self.assertEqual(src.read_bytes(), b"keep me")

    def test_failed_decode_removes_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            packed, dst = [Path(tmp) / name for name in ("a.rle", "b.bin")]
            packed.write_bytes(MAGIC + b"\xffA" * 600 + b"\x01")
            self.assertNotEqual(self.cli("decompress", packed, dst).returncode, 0)
            self.assertFalse(dst.exists())


if __name__ == "__main__":
    unittest.main()
