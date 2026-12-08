#!/usr/bin/env python3
"""S99h: find 0x307 / 0x309 receivers across engine.dll, entitiesmp.dll, rix.exe
+ how the serialized NPC state is rebuilt (does +0x26C travel on the wire?)."""
import pefile, capstone

def load(path):
    pe = pefile.PE(path, fast_load=True)
    img = pe.OPTIONAL_HEADER.ImageBase
    secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
    data = open(path, 'rb').read()
    exp = {}
    try:
        pe.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT'],
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
        for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if e.name:
                exp[img + e.address] = e.name.decode()
    except Exception:
        pass
    return pe, img, secs, data, exp

def text_sec(secs, data):
    for r, vs, raw, nm in secs:
        if nm == '.text':
            return r, raw, data[raw:raw + vs]
    return None

for path, name in (
    ('/home/z/my-project/repo/engine.dll', 'ENGINE'),
    ('/home/z/my-project/repo/entitiesmp.dll', 'ENTITIESMP'),
    ('/home/z/my-project/repo/rix.exe', 'RIX'),
):
    pe, img, secs, data, exp = load(path)
    r = text_sec(secs, data)
    if not r:
        print(name, 'no .text'); continue
    rva, raw, code = r
    print(f'--- {name} (.text @RVA {hex(rva)}, {len(code)} bytes) ---')
    for needle_val in (0x307, 0x309):
        needle = needle_val.to_bytes(2, 'little')
        i = 0
        sites = []
        while True:
            j = code.find(needle, i)
            if j < 0: break
            i = j + 1
            # context: push imm16/imm32 or cmp with imm
            prev = code[j - 2:j]
            tag = ''
            if code[j - 1] == 0x68: tag = 'push imm32'
            elif prev == b'\x66\x68': tag = 'push imm16'
            elif prev in (b'\x81\xf8', b'\x81\xf9', b'\x81\xfa', b'\x81\xfb', b'\x81\xfe', b'\x81\xff'): tag = 'cmp r32, imm32'
            elif prev in (b'\x3d',): tag = 'cmp eax, imm32'
            elif prev in (b'\x66\x81',): tag = 'cmp r16, imm16'
            if tag and (needle_val >= 0x100):
                sites.append((rva + j - (2 if 'imm16' in tag else 1), tag))
        print(f'  0x{needle_val:X}: {len(sites)} sites')
        for va, t in sites[:20]:
            print(f'    {hex(img + va)}  {t}')
