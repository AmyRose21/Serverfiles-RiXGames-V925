#!/usr/bin/env python3
"""s98b: census of EVERY 0x1F40 (8000) immediate in entitiesmp.dll +
rix.exe .text — the item-id<->slot base the user told us about
("cuando debe lanzarse una cria se usa una base de 8000"). For each site:
module, VA, the instruction (capstone), and 32 bytes of context."""
import capstone, struct

def load(path):
    d = open(path,"rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe+6)[0]
    optsz = struct.unpack_from("<H", d, pe+20)[0]
    base = struct.unpack_from("<I", d, pe+0x34)[0]
    secs=[]; off = pe+24+optsz
    for i in range(nsec):
        s=d[off:off+40]; name=s[:8].rstrip(b"\0").decode()
        vsz,va,rsz,ro = struct.unpack_from("<IIII",s,8)
        secs.append((name,va,vsz,ro,rsz)); off+=40
    return d,base,secs

def text_off(secs):
    for name,va,vsz,ro,rsz in secs:
        if name==".text": return ro,va,rsz
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

for path,base,label in [("/home/z/my-project/work/s98/entitiesmp.dll",0x35000000,"entitiesmp"),
                        ("/home/z/my-project/work/s98/rix.exe",0x400000,"rix.exe")]:
    d,b,secs = load(path)
    ro,tva,rsz = text_off(secs)
    text = d[ro:ro+rsz]
    print(f"\n########## {label} .text VA 0x{tva+base:08X} size 0x{rsz:X} ##########")
    hits = 0
    # scan for 68 40 1F 00 00 (push 0x1F40), 3D/81 E8/E9/2D with imm 0x1F40,
    # and any 4-byte 40 1F 00 00 inside .text (then disasm around it)
    i = 0
    L = len(text)
    while True:
        j = text.find(b"\x40\x1F\x00\x00", i)
        if j < 0: break
        i = j+1
        va = base + tva + j
        # disassemble a window starting a bit before to catch the opcode
        start = max(0, j-8)
        code = text[start:start+40]
        insns = list(md.disasm(code, base+tva+start))
        for ins in insns:
            if "0x1f40" in ins.op_str:
                hits += 1
                ctx = text[max(0,j-24):j+24]
                print(f"  VA 0x{ins.address:08X}  {ins.mnemonic:8s} {ins.op_str}")
                print(f"      ctx {ctx.hex()}")
    print(f"  -> {hits} sites with imm 0x1F40")
