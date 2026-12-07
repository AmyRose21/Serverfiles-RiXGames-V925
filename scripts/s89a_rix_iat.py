#!/usr/bin/env python3
"""S89a — rix.exe IAT scan for FASE 3: lobby chat send path + RX logger slots.

Goals:
  1. List ALL engine.dll imports of rix.exe with their IAT slot VAs.
  2. Find ?SendChat@CNetworkLibrary@@ (lobby chat send) and RecvData@CNet
     (RX logger) slots if present.
  3. Find any other chat/network-relevant imports.
  4. Also scan UIToolKit imports of rix.exe (chat box components?).
Outputs findings as text. Pure analysis, no writes to inputs.
"""
import pefile, sys

PE = "/home/z/my-project/repo/work/s89/rix.exe"
pe = pefile.PE(PE, fast_load=True)
pe.parse_data_directories(
    directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
base = pe.OPTIONAL_HEADER.ImageBase
print("base=0x%08X" % base)

KEY = ["SendChat", "RecvData", "PrintChat", "Chat", "Network", "Broker",
       "Buddy", "Console", "Print", "Message", "Shell", "Info", "Warning"]

interesting = {}
all_imports = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address is None:
            continue
        name = imp.name.decode() if imp.name else ("ord%d" % imp.ordinal)
        all_imports.setdefault(dll, []).append((imp.address, name))

# 1) Engine.dll imports, full table (this is the client API surface rix.exe uses)
print("\n=== ENGINE.DLL IMPORTS (%d) ===" % len(all_imports.get("Engine.dll", [])))
for va, name in sorted(all_imports.get("Engine.dll", [])):
    tag = ""
    for k in KEY:
        if k.lower() in name.lower():
            tag = "  <<<< " + k
            break
    if tag or "Chat" in name or "Recv" in name or "Send" in name:
        print("0x%08X  %s%s" % (va, name, tag))

# 2) The exact FASE 3 targets
print("\n=== FASE 3 TARGET SLOTS ===")
for dll in ("Engine.dll", "EntitiesMP.dll", "GameMP.dll", "UIToolKit.dll",
            "GameGUIMP.dll", "EngineGUI.dll"):
    for va, name in all_imports.get(dll, []):
        nl = name.lower()
        if ("sendchat" in nl or "recvdata" in nl or "printchat" in nl
                or "senddata" in nl or "broker" in nl):
            print("%-16s 0x%08X  %s" % (dll, va, name))

# 3) rix.exe imports FROM UIToolKit (179 per dictionary)
print("\n=== UITOOLKIT.DLL IMPORTS (%d) — chat/ui relevant ===" % len(all_imports.get("UIToolKit.dll", [])))
for va, name in sorted(all_imports.get("UIToolKit.dll", [])):
    print("0x%08X  %s" % (va, name))

# 4) section layout (for xref scans)
print("\n=== SECTIONS ===")
for s in pe.sections:
    print("%-8s VA 0x%08X vsize 0x%X raw 0x%X" %
          (s.Name.decode().rstrip('\x00'), s.VirtualAddress + base,
           s.Misc_VirtualSize, s.PointerToRawData))
