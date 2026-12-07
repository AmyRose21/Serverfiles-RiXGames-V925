#!/usr/bin/env python3
"""S89d — Find the lobby TCP crypto inside rix.exe.

The v925 world session key is hardcoded (client must have it too):
  9F 2A A5 12 6B BE AE 02 FC C1 E8 7E 76 24 D5 7D  (IV = 0xC47F = 50303)
Sources: memory/DICCIONARIO-PROTOCOLO-V925.txt (from OUR server decomp).

Plan:
  1. Search the key bytes (and the openrakion world key as control).
  2. Search IV constant 50303 (0xC47F) usages in .text.
  3. WS2_32 imports of rix.exe (send/recv/WSA* IAT slots).
  4. opcode 34 (0x22) + seq+3 patterns near the key/crypto.
"""
import pefile, struct

PE = "/home/z/my-project/repo/work/s89/rix.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections]
data = open(PE, 'rb').read()

def off2va(off):
    for n, r, vs, pr, sz in secs:
        if pr <= off < pr + sz:
            return base + r + (off - pr)
    return None

def sec_of_va(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return n
    return None

KEY = bytes([0x9F, 0x2A, 0xA5, 0x12, 0x6B, 0xBE, 0xAE, 0x02,
             0xFC, 0xC1, 0xE8, 0x7E, 0x76, 0x24, 0xD5, 0x7D])
OPENRAKION_KEY = bytes([0xE1, 0x3A, 0x7E, 0xF5, 0x37, 0x2C, 0x10, 0x4D,
                        0x4E, 0xCE, 0xB3, 0x0C, 0x56, 0x26, 0xA4, 0x8E])

print("=== AES KEY SEARCH ===")
for label, key in (("v925-RiX key", KEY), ("openrakion key", OPENRAKION_KEY)):
    start = 0
    hits = []
    while True:
        i = data.find(key, start)
        if i < 0:
            break
        va = off2va(i)
        hits.append((i, va))
        start = i + 1
    print("%s: %d hits %s" % (label, len(hits),
          ["0x%08X(%s)" % (v, sec_of_va(v)) for _, v in hits[:6]]))

# partial key fragments (in case stored in a different order / interleaved)
print("\n=== key 8-byte prefix search ===")
for frag, lbl in ((KEY[:8], "v925 first8"), (KEY[8:], "v925 last8")):
    start = 0
    hits = []
    while True:
        i = data.find(frag, start)
        if i < 0:
            break
        va = off2va(i)
        if va:
            hits.append(va)
        start = i + 1
    print("%s: %s" % (lbl, ["0x%08X(%s)" % (v, sec_of_va(v)) for v in hits[:6]]))

# IV 50303 (0xC47F) as immediate
print("\n=== IV 0xC47F (50303) immediates in .text ===")
ivpat = struct.pack('<I', 50303)
start = 0
ivhits = []
while True:
    i = data.find(ivpat, start)
    if i < 0:
        break
    va = off2va(i)
    if va and sec_of_va(va) == '.text':
        ivhits.append(va)
    start = i + 1
print("hits: %s" % ["0x%08X" % v for v in ivhits[:20]])

# WS2_32 imports
print("\n=== WS2_32 IMPORTS ===")
pe.parse_data_directories(
    directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    if entry.dll.decode().lower() == 'ws2_32.dll':
        for imp in entry.imports:
            nm = imp.name.decode() if imp.name else ("ord%d" % imp.ordinal)
            print("0x%08X  %s" % (imp.address, nm))
