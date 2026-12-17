import unittest
from pathlib import Path

from devxsave.mpq import MPQArchive, MPQError, _load_stormlib


class StormLibReadTests(unittest.TestCase):
    def test_reads_an_entry_from_a_read_only_archive(self) -> None:
        try:
            _load_stormlib()
        except MPQError:
            self.skipTest("StormLib is not installed")
        fixture = Path(__file__).parent / "fixtures" / "read-only.mpq"
        with MPQArchive(fixture) as archive:
            self.assertTrue(archive.has_file("fixture.txt"))
            self.assertEqual(archive.read("fixture.txt"), b"read-only MPQ test")


if __name__ == "__main__":
    unittest.main()
