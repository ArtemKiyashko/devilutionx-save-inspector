import ctypes
import tempfile
import unittest
from pathlib import Path

from devxsave.mpq import MPQArchive, MPQError, _load_stormlib, _set_signatures


class StormLibReadTests(unittest.TestCase):
    def test_reads_an_entry_from_a_read_only_archive(self) -> None:
        try:
            library = _load_stormlib()
        except MPQError:
            self.skipTest("StormLib is not installed")
        _set_signatures(library)

        handle_type = ctypes.c_void_p
        dword = ctypes.c_uint32
        library.SFileCreateArchive.argtypes = [
            ctypes.c_char_p,
            dword,
            dword,
            ctypes.POINTER(handle_type),
        ]
        library.SFileCreateArchive.restype = ctypes.c_bool
        library.SFileCreateFile.argtypes = [
            handle_type,
            ctypes.c_char_p,
            ctypes.c_uint64,
            dword,
            dword,
            dword,
            ctypes.POINTER(handle_type),
        ]
        library.SFileCreateFile.restype = ctypes.c_bool
        library.SFileWriteFile.argtypes = [
            handle_type,
            ctypes.c_void_p,
            dword,
            dword,
        ]
        library.SFileWriteFile.restype = ctypes.c_bool
        library.SFileFinishFile.argtypes = [handle_type]
        library.SFileFinishFile.restype = ctypes.c_bool

        payload = b"read-only MPQ test"
        with tempfile.TemporaryDirectory() as temporary_directory:
            archive_path = Path(temporary_directory) / "fixture.mpq"
            archive_handle = handle_type()
            self.assertTrue(
                library.SFileCreateArchive(
                    str(archive_path).encode(), 0x00100000, 4, ctypes.byref(archive_handle)
                )
            )
            try:
                file_handle = handle_type()
                self.assertTrue(
                    library.SFileCreateFile(
                        archive_handle,
                        b"fixture.txt",
                        0,
                        len(payload),
                        0,
                        0x01000000,
                        ctypes.byref(file_handle),
                    )
                )
                try:
                    buffer = ctypes.create_string_buffer(payload)
                    self.assertTrue(
                        library.SFileWriteFile(
                            file_handle, buffer, len(payload), 0
                        )
                    )
                    self.assertTrue(library.SFileFinishFile(file_handle))
                finally:
                    library.SFileCloseFile(file_handle)
            finally:
                library.SFileCloseArchive(archive_handle)

            with MPQArchive(archive_path) as archive:
                self.assertTrue(archive.has_file("fixture.txt"))
                self.assertEqual(archive.read("fixture.txt"), payload)


if __name__ == "__main__":
    unittest.main()
