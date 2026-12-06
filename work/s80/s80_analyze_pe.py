#!/usr/bin/env python3
"""S80 — PE analysis of the RiX client: rix.exe imports + DLL import/export inventory."""
import pefile, os, sys, hashlib

BASE = '/home/z/my-project'
EXE = os.path.join(BASE, 'upload/rix.exe')
BIN = os.path.join(BASE, 'workspace/client-bin')

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest().upper()

def pe_info(path, want_imports=True, want_exports=True):
    try:
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
                         pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    except Exception as e:
        return None
    info = {'md5': md5(path), 'size': os.path.getsize(path)}
    info['machine'] = hex(pe.FILE_HEADER.Machine)
    info['timestamp'] = pe.FILE_HEADER.TimeDateStamp
    info['bits'] = 64 if pe.FILE_HEADER.Machine == 0x8664 else 32
    info['entry'] = hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint)
    info['imagebase'] = hex(pe.OPTIONAL_HEADER.ImageBase)
    imports = {}
    if want_imports and hasattr(pe, 'DIRECTORY_ENTRY_IMPORT'):
        for d in pe.DIRECTORY_ENTRY_IMPORT:
            funcs = []
            for imp in d.imports:
                funcs.append(imp.name.decode() if imp.name else f'ord{imp.ordinal}')
            imports[d.dll.decode().lower()] = funcs
    info['imports'] = imports
    exports = []
    if want_exports and hasattr(pe, 'DIRECTORY_ENTRY_EXPORT'):
        for sym in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if sym.name:
                exports.append(sym.name.decode())
    info['exports'] = exports
    sections = [(s.Name.decode(errors='replace').rstrip('\x00'),
                 hex(s.VirtualAddress), s.Misc_VirtualSize,
                 hex(s.SizeOfRawData)) for s in pe.sections]
    info['sections'] = sections
    pe.close()
    return info

print('=' * 78)
print('RIX.EXE (client executable)')
print('=' * 78)
e = pe_info(EXE)
print(f"MD5 {e['md5']}  size {e['size']:,}  {e['bits']}-bit  entry RVA {e['entry']}  base {e['imagebase']}")
print(f"timestamp {e['timestamp']} ({__import__('datetime').datetime.utcfromtimestamp(e['timestamp'])})")
print('sections:', ', '.join(f"{n}@{va} vsz={vs}" for n, va, vs, rs in e['sections']))
print(f"\nIMPORTS ({len(e['imports'])} DLLs):")
for dll, funcs in sorted(e['imports'].items()):
    print(f"\n  {dll}  ({len(funcs)} imports)")
    for f in funcs:
        print(f"    - {f}")
print(f"\nEXPORTS: {e['exports'][:20]}")

print()
print('=' * 78)
print('CLIENT BIN DLLs — import summary (which DLLs each module pulls in)')
print('=' * 78)
interesting = ['gamemp.dll', 'gameguimp.dll', 'enginegui.dll', 'engine.dll',
               'uitoolkit.dll', 'keyhook.dll', 'shaders.dll', 'eview3d.dll',
               'entitiesmp.dll', 'buddy2.dll', 'rdmex.dll', 'mmtdetail.dll',
               'MemDog.dll', 'immwrapper.dll', 'bugtrap.dll', 'IFC22.dll']
for name in interesting:
    p = os.path.join(BIN, name)
    if not os.path.exists(p):
        continue
    i = pe_info(p)
    if not i:
        print(f"\n## {name}: PARSE FAIL")
        continue
    print(f"\n## {name}  ({i['bits']}-bit, base {i['imagebase']}, entry {i['entry']}, "
          f"{len(i['imports'])} imported DLLs, {len(i['exports'])} exports)")
    for dll in sorted(i['imports']):
        nfuncs = len(i['imports'][dll])
        print(f"   -> {dll} ({nfuncs})")
    if i['exports']:
        print(f"   exports: {i['exports'][:15]}")
