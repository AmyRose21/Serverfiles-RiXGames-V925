#!/usr/bin/env python3
"""Dump ALL exports (name -> RVA) of a PE DLL, sorted by RVA.
Rebuilt S16 asset (sandbox recycled work/). Usage:
  python3 pe_exports.py <dll> <out_all> [out_npc]
out_npc (optional): only symbols whose mangled name starts with a
creature-relevant class prefix (CNpc/CEnemy/CWatcher/C Tactics...).
"""
import sys, pefile

def main():
    dll, out_all = sys.argv[1], sys.argv[2]
    out_npc = sys.argv[3] if len(sys.argv) > 3 else None
    pe = pefile.PE(dll, fast_load=False)
    rows = []
    for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if exp.name is None:
            continue
        name = exp.name.decode(errors="replace")
        rows.append((exp.address, name))  # address = RVA
    rows.sort()
    with open(out_all, "w", encoding="utf-8") as f:
        for rva, name in rows:
            f.write(f"{rva:08X} {name}\n")
    print(f"{len(rows)} exports -> {out_all}")
    if out_npc:
        keep = []
        for rva, name in rows:
            if ("CNpc" in name or "CEnemy" in name or "CWatcher" in name
                    or "Tactic" in name or "Patrol" in name
                    or "NpcWatcher" in name):
                keep.append((rva, name))
        with open(out_npc, "w", encoding="utf-8") as f:
            for rva, name in keep:
                f.write(f"{rva:08X} {name}\n")
        print(f"{len(keep)} creature-related -> {out_npc}")

if __name__ == "__main__":
    main()
