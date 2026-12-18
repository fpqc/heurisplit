import tempfile
import unittest
from pathlib import Path
import os
import corpus


class Rotation(unittest.TestCase):
    def test_rotate_only_verified_payloads(self):
        Path("build").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir="build") as tmp:
            root = Path(tmp)
            files = []
            for i in range(3):
                p = root / "new"
                p.write_bytes(bytes([i])*10)
                p = p.rename(root / (corpus.sha(p)+".conllu"))
                os.utime(p, (100000+i, 100000+i))
                files.append(p)
            other = root / "private.conllu"
            other.write_bytes(b"mine")
            corpus.reserve(root, 10, 34, {files[0]})
            self.assertTrue(files[0].exists())
            self.assertFalse(files[1].exists())
            self.assertTrue(files[2].exists())
            with self.assertRaises(OSError):
                corpus.reserve(root, 34, 34, set(files))
            self.assertEqual(b"mine", other.read_bytes())
            with self.assertRaises(ValueError):
                corpus.reserve(root, 35, 34, set())


if __name__ == "__main__":
    unittest.main()
