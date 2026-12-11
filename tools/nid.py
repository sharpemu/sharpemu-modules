# SPDX-License-Identifier: GPL-3.0-or-later

import base64
import hashlib
import struct
import sys

NID_SUFFIX = bytes.fromhex("518D64A635DED8C1E6B039B1C3E55230")
ID_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-"


def nid(name):
    digest = hashlib.sha1(name.encode("ascii") + NID_SUFFIX).digest()
    value = struct.unpack("<Q", digest[:8])[0]
    return base64.b64encode(struct.pack(">Q", value)).decode("ascii")[:11].replace("/", "-")


def encode_id(value):
    if value < 0x40:
        return ID_ALPHABET[value]
    if value < 0x1000:
        return ID_ALPHABET[value >> 6] + ID_ALPHABET[value & 0x3F]
    return ID_ALPHABET[(value >> 12) & 0x3F] + ID_ALPHABET[(value >> 6) & 0x3F] + ID_ALPHABET[value & 0x3F]


if __name__ == "__main__":
    for argument in sys.argv[1:]:
        print(f"{nid(argument)} {argument}")
