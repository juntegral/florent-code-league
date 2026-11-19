"""PNG writer shared by the map generators (same colours as mkpng.py, which made the first three maps)."""
import struct
import zlib

C = {'.': (0, 0, 0), '#': (0x44, 0x46, 0x5E), 'T': (0x5A, 0xD4, 0xFF), 'V': (0xA0, 0x60, 0xFF),
     'A': (0xFF, 0xBF, 0x40), 'B': (0x6E, 0xAA, 0xFF)}


def png(rows, path):
    h = len(rows)
    w = len(rows[0])
    raw = b''.join(b'\x00' + b''.join(bytes(C[c]) for c in r) for r in rows)

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))
