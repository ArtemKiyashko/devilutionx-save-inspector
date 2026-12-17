import unittest

from devxsave.codec import SaveDecodeError, decode


class SaveCodecTests(unittest.TestCase):
    def test_decodes_reference_vector(self) -> None:
        encoded = bytes.fromhex(
            "26088242229157fdbdd093b76d703c18162176401602862b4ee42394d2becb97"
            "19154f6c36571323626df42b4ee42394d2becb9719154f6c36571323626df42b"
            "f9efaf5b00170000"
        )

        self.assertEqual(decode(encoded, "xrgyrkj1"), b"DevilutionX test vector")

    def test_rejects_invalid_length(self) -> None:
        with self.assertRaises(SaveDecodeError):
            decode(b"not an encoded save", "xrgyrkj1")

    def test_rejects_checksum_mismatch(self) -> None:
        encoded = bytearray.fromhex(
            "26088242229157fdbdd093b76d703c18162176401602862b4ee42394d2becb97"
            "19154f6c36571323626df42b4ee42394d2becb9719154f6c36571323626df42b"
            "f9efaf5b00170000"
        )
        encoded[0] ^= 0xFF

        with self.assertRaises(SaveDecodeError):
            decode(bytes(encoded), "xrgyrkj1")
