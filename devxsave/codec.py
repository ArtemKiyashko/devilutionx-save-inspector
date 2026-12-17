from __future__ import annotations

import struct

_MASK = 0xFFFFFFFF
_INITIAL_STATE = (0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0)
_KEY_WORDS = (
    2908958655,
    4146550480,
    658981742,
    1113311088,
    3927878744,
    679301322,
    1760465731,
    3305370375,
    2269115995,
    3928541685,
    580724401,
    2607446661,
    2233092279,
    2416822349,
    4106933702,
    3046442503,
)

PASSWORDS = (
    "xrgyrkj1",
    "szqnlsk1",
    "adslhfb1",
    "lshbkfg1",
)


class SaveDecodeError(Exception):
    """Raised when a DevilutionX-encoded archive entry is invalid."""


def _rotate(word: int, bits: int) -> int:
    if word & 0x80000000:
        return (((0xFFFFFFFF << bits) | (word >> (32 - bits))) & _MASK)
    return (((word << bits) | (word >> (32 - bits))) & _MASK)


def _process_block(state: tuple[int, ...], words: tuple[int, ...] | list[int]) -> tuple[int, ...]:
    schedule = list(words) + [0] * (80 - len(words))
    for index in range(16, 80):
        schedule[index] = (
            schedule[index - 16]
            ^ schedule[index - 14]
            ^ schedule[index - 8]
            ^ schedule[index - 3]
        ) & _MASK

    a, b, c, d, e = state
    for index in range(80):
        if index < 20:
            function = (b & c) | ((~b) & d)
            constant = 0x5A827999
        elif index < 40:
            function = b ^ c ^ d
            constant = 0x6ED9EBA1
        elif index < 60:
            function = (b & c) | (b & d) | (c & d)
            constant = 0x8F1BBCDC
        else:
            function = b ^ c ^ d
            constant = 0xCA62C1D6
        temp = (_rotate(a, 5) + function + e + schedule[index] + constant) & _MASK
        e, d, c, b, a = d, c, _rotate(b, 30), a, temp

    return tuple(
        (state[index] + value) & _MASK
        for index, value in enumerate((a, b, c, d, e))
    )


def _initial_state(password: str) -> tuple[int, ...]:
    encoded = password.encode("ascii")
    repeated = (encoded * (64 // len(encoded) + 1))[:64]
    password_words = struct.unpack("<16I", repeated)
    password_digest = _process_block(_INITIAL_STATE, password_words)
    key = [
        word ^ password_digest[(index + 3) % 5]
        for index, word in enumerate(_KEY_WORDS)
    ]
    return _process_block(_INITIAL_STATE, key)


def decode(data: bytes, password: str) -> bytes:
    if len(data) <= 8 or (len(data) - 8) % 64 != 0:
        raise SaveDecodeError("Invalid encoded save entry length")

    block_bytes = len(data) - 8
    state = _initial_state(password)
    output = bytearray()
    for offset in range(0, block_bytes, 64):
        encrypted = struct.unpack_from("<16I", data, offset)
        plain_words = [
            encrypted[index] ^ state[index % 5] for index in range(16)
        ]
        output.extend(struct.pack("<16I", *plain_words))
        state = _process_block(state, plain_words)

    checksum, error, last_chunk_size = struct.unpack_from("<IBB", data, block_bytes)
    if error != 0 or checksum != state[0]:
        raise SaveDecodeError("Save entry checksum does not match")
    if not 1 <= last_chunk_size <= 64:
        raise SaveDecodeError("Invalid save entry final-chunk size")

    decoded_size = block_bytes + last_chunk_size - 64
    if not 0 < decoded_size <= block_bytes:
        raise SaveDecodeError("Invalid decoded save entry size")
    return bytes(output[:decoded_size])


def decode_with_known_passwords(data: bytes) -> bytes:
    for password in PASSWORDS:
        try:
            return decode(data, password)
        except SaveDecodeError:
            continue
    raise SaveDecodeError("No supported DevilutionX save password validated the entry")
