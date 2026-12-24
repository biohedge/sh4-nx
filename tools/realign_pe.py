#!/usr/bin/env python3
"""Rewrites a PE so every section's raw data sits at file offset == RVA (file alignment 0x1000): what
tools/pe2xbe.py, seeds.py and fix_functions.py assume. "SILENT HILL 4.exe" is 0x200-aligned.

Usage: realign_pe.py game/sh4.exe build/sh4a.exe
"""
import struct, sys

d = bytearray(open(sys.argv[1], 'rb').read())
pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
optsz = struct.unpack_from('<H', d, pe + 20)[0]
opt = pe + 24
sh = opt + optsz
secs = [struct.unpack_from('<8sIIII', d, sh + i * 40) for i in range(nsec)]
end = max(va + max(vs, rs) for _, vs, va, rs, _ in secs)
out = bytearray(end)
hdr_end = sh + nsec * 40
out[:hdr_end] = d[:hdr_end]
for i, (name, vs, va, rs, ro) in enumerate(secs):
    # GOG v7: переход из 0x52E20A ведёт в код, дописанный в выравнивание .text.
    # В SizeOfRawData попали только первые четыре байта из 34.
    if (name.rstrip(b'\0') == b'.text' and va + rs == 0x1B6294 and
            d[ro + 0x12E20A - va:ro + 0x12E20F - va] == bytes.fromhex('e981800800')):
        tail = bytes.fromhex('803de61a0901007408d80da8725b00eb06d80d9c725b00d80dc85b5c00e95e7ff7ff')
        start = ro + 0x1B6290 - va
        if d[start:start + len(tail)] != tail:
            sys.exit('Неизвестный код GOG по адресу 0x5B6290')
        rs = 0x1B6290 + len(tail) - va
        struct.pack_into('<I', out, sh + i * 40 + 16, rs)
    out[va:va + rs] = d[ro:ro + rs]
    struct.pack_into('<I', out, sh + i * 40 + 20, va)  # PointerToRawData = RVA
struct.pack_into('<I', out, opt + 36, 0x1000)  # FileAlignment
struct.pack_into('<I', out, opt + 60, 0x1000)  # SizeOfHeaders
open(sys.argv[2], 'wb').write(out)
print(f'{sys.argv[2]}: {len(out)} bytes, {nsec} sections realigned')
