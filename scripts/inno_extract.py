#!/usr/bin/env python3
"""
S100 — Full Inno Setup 5.4.2 (ANSI, 32-bit) extractor for RKIS_Ver190715_ver1085.
Ported from innoextract (GPL) src/stream/block.cpp + src/setup/*.cpp, version gates
statically resolved for INNO_VERSION(5,4,2), and jrsoftware issrc is-5_4_3 Struct.pas.

Streams:
  exe @54272: SetupID(64B) + block-stream#1 (header+entries+wizard) + block-stream#2 (data entries)
  slices (1a=0, 1b=1): 'idska32\x1a' + u32 totalsize; chunks at absolute offsets,
    each 'zlb\x1a' + [arc4] + lzma1 stream (5B props+dict header); cross-slice chunks
    continue at offset 12 of the next slice.
Files with CallInstructionOptimized need the exefilter 5309 (call/jmp relative).
"""
import binascii, lzma, os, re, struct, sys, zlib

EXE = "/home/z/my-project/uploads-1085/extracted/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085.exe"
SLICES = {
    0: "/home/z/my-project/uploads-1085/extracted/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085-1a.bin",
    1: "/home/z/my-project/uploads-1085/extracted/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085-1b.bin",
}
OUTDIR = "/home/z/my-project/uploads-1085/game1085"

# ---------------------------------------------------------------- primitives
class R:
    __slots__ = ("d", "p")
    def __init__(s, data, pos=0): s.d, s.p = data, pos
    def u8(s):  v = s.d[s.p]; s.p += 1; return v
    def bo(s):  v = s.d[s.p] != 0; s.p += 1; return v
    def u16(s): v = struct.unpack_from("<H", s.d, s.p)[0]; s.p += 2; return v
    def u32(s): v = struct.unpack_from("<I", s.d, s.p)[0]; s.p += 4; return v
    def i16(s): v = struct.unpack_from("<h", s.d, s.p)[0]; s.p += 2; return v
    def i32(s): v = struct.unpack_from("<i", s.d, s.p)[0]; s.p += 4; return v
    def u64(s): v = struct.unpack_from("<Q", s.d, s.p)[0]; s.p += 8; return v
    def take(s, n): v = s.d[s.p:s.p+n]; s.p += n; return v
    def str_(s):
        n = s.u32()
        return s.take(n)
    def enum(s): return s.u8()          # stored_enum: 1 byte
    def flags(s, nbits):                  # stored_flag_reader: 1 byte per 8 bits
        nbytes = (nbits + 7) // 8
        b = s.take(nbytes)
        if nbytes == 3: s.take(1)        # 3-byte sets padded to 4
        return int.from_bytes(b, "little")
    def bitset(s, nbits):                 # stored_bitfield: 1 byte per 8 bits, pad at 3
        n = (nbits + 7) // 8
        b = s.take(n)
        if n == 3: s.take(1)
        return b
    def winver(s):
        # windows_version::load (>=1.3.19): 2 x [u16 build, u8 minor, u8 major] + 2 service pack bytes
        s.u16(); s.u8(); s.u8()
        s.u16(); s.u8(); s.u8()
        s.u8(); s.u8()
    def winver_range(s):
        s.winver(); s.winver()

# ---------------------------------------------------------------- block stream
def lzma1_raw(stream):
    if not stream: return b""
    props = stream[0]
    if props > 225: raise ValueError(f"lzma props {props}")
    pb, lp, lc = props // 45, (props % 45) // 9, props % 9
    dsz = struct.unpack_from("<I", stream, 1)[0]
    flt = [{"id": lzma.FILTER_LZMA1, "dict_size": max(dsz, 4096), "lc": lc, "lp": lp, "pb": pb}]
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=flt)
    try:
        return d.decompress(stream[5:])
    except lzma.LZMAError:
        return b""

def lzma2_raw(stream):
    """Inno LZMA2: 1 prop byte (dict size like xz) + raw lzma2 stream."""
    if not stream: return b""
    prop = stream[0]
    if prop > 40: raise ValueError(f"lzma2 prop {prop}")
    dsz = 0xFFFFFFFF if prop == 40 else ((2 | (prop & 1)) << (prop // 2 + 11))
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                              filters=[{"id": lzma.FILTER_LZMA2, "dict_size": dsz}])
    try:
        return d.decompress(stream[1:])
    except lzma.LZMAError:
        return b""

def read_block(r):
    if r.p + 9 > len(r.d): return None
    exp = r.u32()
    hdr = r.d[r.p:r.p+5]
    stored = r.u32()
    comp = r.u8()
    if binascii.crc32(hdr) & 0xFFFFFFFF != exp:
        return None
    payload = r.take(stored)
    data = bytearray(); q = 0
    while q < len(payload):
        ccrc = struct.unpack_from("<I", payload, q)[0]; q += 4
        n = min(4096, len(payload) - q)
        ch = payload[q:q+n]; q += n
        if binascii.crc32(ch) & 0xFFFFFFFF != ccrc: raise ValueError("chunk crc")
        data += ch
    data = bytes(data)
    if comp == 0: return data
    if comp == 1: return lzma1_raw(data)
    if comp == 2: return zlib.decompress(data)
    raise ValueError(f"comp {comp}")

# ---------------------------------------------------------------- entry loaders (5.4.2)
def load_condition(r):
    r.str_(); r.str_(); r.str_(); r.str_()      # components, tasks, languages, check
    r.str_(); r.str_()                           # after_install, before_install (4.1.0+)

def load_header(r):
    h = {}
    for k in ("app_name", "app_ver_name", "app_id", "app_copyright", "app_publisher",
              "app_publisher_url", "app_support_phone", "app_support_url", "app_updates_url",
              "app_version", "default_dir_name", "default_group_name", "base_filename",
              "license_text", "info_before", "info_after",            # 5.2.5+ placement
              "uninstall_files_dir", "uninstall_name", "uninstall_icon", "app_mutex",
              "default_user_name", "default_user_org", "default_serial",
              "app_readme", "app_contact", "app_comments", "app_modify_path",
              "create_uninstall_reg_key", "uninstallable"):
        h[k] = r.str_()
    h["compiled_code"] = r.str_()                 # 5.2.5+ (second placement)
    h["lead_bytes"] = r.bitset(256)               # 2.0.6+ ANSI
    for k in ("lang", "msg", "perm", "type", "comp", "task", "dir", "file", "data",
              "icon", "ini", "reg", "del", "uninsdel", "run", "uninsrun"):
        h[k + "_count"] = r.u32()
    r.winver_range()                              # MinVersion + OnlyBelowVersion (2 x 10B)
    h["back_color"] = r.u32(); h["back_color2"] = r.u32(); h["img_back_color"] = r.u32()
    return h

def load_header_tail(r):
    """After image_back_color for 5.4.2: no small_image_back_color (>=5.0.4),
    no wizard_style/alpha_format (6.0/5.5.7+). Then: password, salt, disk, enums, flags."""
    h = {}
    h["password_sha1"] = r.take(20)                # PasswordHash: TSHA1Digest (5.3.9+)
    h["encryption_flag_bit"] = 37
    h["password_salt"] = b"PasswordCheckHash" + r.take(8)   # 4.2.2+
    h["extra_disk_space"] = r.u64()
    h["slices_per_disk"] = r.u32()
    h["uninstall_log_mode"] = r.enum()             # 1.3.0+
    # uninstall_style: 5.4.2 >= 5.0.0 -> ModernStyle, NO byte read
    h["dir_exists_warning"] = r.enum()             # 1.3.6+
    h["privileges_required"] = r.enum()           # 5.3.7+
    h["show_language_dialog"] = r.enum()          # 4.0.10+
    h["language_detection"] = r.enum()
    h["compression"] = r.enum()                   # 5.3.9+ method_3: 0 stored 1 zlib 2 bzip2 3 lzma1 4 lzma2
    h["arch_allowed"] = r.flags(2)                 # 5.1.0+: 2 flag reads... each stored_flags
    h["arch_64"] = r.flags(2)
    h["disable_dir_page"] = r.enum()               # 5.3.3+
    h["disable_group_page"] = r.enum()
    h["uninstall_display_size"] = r.u32()          # 5.3.6..5.5.0
    # header flags for 5.4.2 (order from header.cpp load_flags):
    n = 0
    n += 1  # DisableStartupPrompt
    n += 1  # CreateAppDir
    n += 1  # AllowNoIcons
    n += 1  # AlwaysRestart
    n += 1  # AlwaysUsePersonalGroup
    n += 4  # WindowVisible/ShowCaption/Resizable/StartMaximized
    n += 1  # EnableDirDoesntExistWarning
    n += 1  # Password
    n += 1  # AllowRootDirectory
    n += 1  # DisableFinishedPage
    n += 1  # ChangesAssociations (<5.6.1 YES)
    n += 1  # UsePreviousAppDir
    n += 1  # BackColorHorizontal
    n += 1  # UsePreviousGroup
    n += 1  # UpdateUninstallLogAppName
    n += 1  # UsePreviousSetupType
    n += 6  # DisableReadyMemo, AlwaysShowComponentsList, FlatComponentsList, ShowComponentSizes, UsePreviousTasks, DisableReadyPage
    n += 2  # AlwaysShowDirOnReadyPage, AlwaysShowGroupOnReadyPage
    n += 1  # AllowUNCPath
    n += 2  # UserInfoPage, UsePreviousUserInfo
    n += 1  # UninstallRestartComputer
    n += 1  # RestartIfNeededByRun
    n += 1  # ShowTasksTreeLines
    n += 1  # AllowCancelDuringInstall
    n += 1  # WizardImageStretch
    n += 2  # AppendDefaultDirName/GroupName
    n += 1  # EncryptionUsed
    n += 1  # ChangesEnvironment
    n += 1  # ShowUndisplayableLanguages (ANSI)
    n += 1  # SetupLogging
    n += 1  # SignedUninstaller
    n += 1  # UsePreviousLanguage
    n += 1  # DisableWelcomePage
    # = 44 options -> 6 bytes; EncryptionUsed = ordinal 37 (byte 4, bit 5)
    h["flags"] = r.flags(n)
    return h

def load_language(r):
    e = {}
    e["name"] = r.str_(); e["lang_name"] = r.str_()
    for k in ("dialog_font", "title_font", "welcome_font", "copyright_font"): e[k] = r.str_()
    e["data"] = r.str_(); e["license"] = r.str_(); e["info_before"] = r.str_(); e["info_after"] = r.str_()
    e["lang_id"] = r.u32(); e["codepage"] = r.u32()
    e["dfs"] = r.u32(); e["tfs"] = r.u32(); e["wfs"] = r.u32(); e["cfs"] = r.u32()
    e["rtl"] = r.bo()
    return e

def load_message(r):
    r.str_(); r.str_(); r.i32()

def load_type(r):
    r.str_(); r.str_(); r.str_(); r.str_()     # name, description, languages, check
    r.winver_range()
    r.flags(1)                                  # stored_type_flags: 1 flag
    r.enum()                                    # setup type 4.0.3+
    r.u64()                                      # size

def load_component(r):
    r.str_(); r.str_(); r.str_(); r.str_(); r.str_()  # name, desc, types, languages, check
    r.u64()                                     # extra disk space
    r.i32()                                     # level
    r.bo()                                      # used
    r.winver_range()
    r.flags(5)                                  # component flags_2 (4.2.3+): 5 flags
    r.u64()                                     # size

def load_task(r):
    r.str_(); r.str_(); r.str_(); r.str_(); r.str_(); r.str_()  # name,desc,group_desc,components,languages,check
    r.i32(); r.bo()                             # level, used
    r.winver_range()
    n = 5                                       # toExclusive..toDontInheritCheck
    r.flags(n)

def load_directory(r):
    r.str_()                                    # name
    load_condition(r)
    r.u32()                                     # attributes (2.0.11+)
    r.winver_range()
    r.i16()                                     # permission (4.1.0+)
    r.flags(5)                                  # options_1 (5.2.0+): 5 flags

def load_file(r):
    e = {}
    e["source"] = r.str_(); e["dest"] = r.str_(); e["font"] = r.str_()
    # strong_assembly_name 5.2.5+
    e["assembly"] = r.str_()
    load_condition(r)
    r.winver_range()
    e["location"] = r.u32()
    e["attributes"] = r.u32()
    e["external_size"] = r.u64()
    e["permission"] = r.i16()
    n = 32                                      # file flags for 5.4.2 (see analysis)
    e["flags"] = r.flags(n)
    e["type"] = r.enum()                        # stored_file_type_0 (5.0.0+): 2 values
    return e

def load_icon(r):
    for _ in range(5): r.str_()                 # name, filename, parameters, working_dir, icon_file
    r.str_()                                    # comment
    load_condition(r)
    r.str_()                                    # app_user_model_id (5.3.5+)
    r.winver_range()
    r.i32()                                     # icon_index
    r.i32()                                     # show_command
    r.enum()                                    # close_on_exit
    r.u16()                                     # hotkey
    r.flags(5)                                  # icon flags 5.4.2: NeverUninstall, CreateOnlyIfFileExists, UseAppPaths, [FolderShortcut 5.0.3..6.3.0], [ExcludeFromShowInNewInstall 5.4.2+]
def load_ini(r):
    r.str_(); r.str_(); r.str_(); r.str_()      # inifile, section, key, value
    load_condition(r); r.winver_range()
    r.flags(5)                                  # ini flags: 5

def load_registry(r):
    r.str_(); r.str_(); r.str_()                # key, name, value
    load_condition(r); r.winver_range()
    r.u32()                                     # hive
    r.i16()                                     # permission
    r.enum()                                    # type (5.2.5+ = _2)
    r.flags(11)                                 # reg flags 5.4.2

def load_delete(r):
    r.str_()
    load_condition(r); r.winver_range()
    r.enum()

def load_run(r):
    r.str_(); r.str_(); r.str_(); r.str_()      # name, parameters, working_dir, run_once_id
    r.str_(); r.str_(); r.str_()                # status_message, verb(5.1.13+), description
    load_condition(r); r.winver_range()
    r.i32()                                     # show_command
    r.enum()                                    # wait
    r.flags(11)                                 # run flags 5.4.2

def load_data_entry(r):
    e = {}
    e["first_slice"] = r.u32(); e["last_slice"] = r.u32()
    e["chunk_offset"] = r.u32()
    e["file_suboffset"] = r.u64()
    e["file_size"] = r.u64()
    e["chunk_size"] = r.u64()
    e["sha1"] = r.take(20)
    e["filetime"] = r.u64()                              # filetime
    r.u32(); r.u32()                            # file version ms/ls
    # data flags for 5.4.2: VersionInfoValid, VersionInfoNotValid, TimeStampInUTC(4.0.10),
    # IsUninstallerExe(4.1.0), CallInstructionOptimized(4.1.8), Touch(4.2.0),
    # ChunkEncrypted(4.2.2), ChunkCompressed(4.2.5), SolidBreak(5.1.13) = 9 flags
    fl = r.flags(9)
    e["call_filtered"] = bool(fl & 0x10)
    e["encrypted"] = bool(fl & 0x40)
    e["compressed"] = bool(fl & 0x80)
    return e

# ---------------------------------------------------------------- exefilter 5309
def exefilter_5309(data):
    """inno_exe_decoder_5200 with flip_high_bytes=True (5.3.9+)."""
    out = bytearray()
    offset = 0
    i = 0
    n = len(data)
    while i < n:
        b = data[i]; i += 1
        out.append(b); offset += 1
        if b != 0xE8 and b != 0xE9:
            continue
        block_left = 0x10000 - ((offset - 1) % 0x10000)
        if block_left < 5:
            continue
        if i + 4 > n:
            out.extend(data[i:]); break
        buf = data[i:i+4]; i += 4; offset += 4
        if buf[3] == 0x00 or buf[3] == 0xFF:
            addr = offset & 0xFFFFFF
            rel = (buf[0] | (buf[1] << 8) | (buf[2] << 16)) - addr
            rel &= 0xFFFFFF
            b0, b1, b2 = rel & 0xFF, (rel >> 8) & 0xFF, (rel >> 16) & 0xFF
            b3 = buf[3]
            if rel & 0x800000:
                b3 ^= 0xFF
            out += bytes((b0, b1, b2, b3))
        else:
            out += buf
    return bytes(out)

# ---------------------------------------------------------------- slice reading
_slices = {}
def decompress_chunk(comp, raw):
    """comp = header CompressMethod (3=lzma1 4=lzma2 for 5.4.x method_3)."""
    if comp == 0: return raw
    if comp == 3: return lzma1_raw(raw)
    if comp == 4: return lzma2_raw(raw)
    if comp == 1: return zlib.decompress(raw)
    raise ValueError(f"compress method {comp} not supported")

def extract_file(loc, comp, verify=True):
    """Extract one file's bytes from the slices given its data-entry location."""
    e = loc
    if e["first_slice"] not in SLICES:
        raise KeyError(f"slice {e['first_slice']} not mapped")
    chunk = read_chunk(e["first_slice"], e["last_slice"], e["chunk_offset"], e["chunk_size"] + 4)
    if chunk[:4] != b"zlb\x1a":
        raise ValueError(f"bad chunk magic at slice{e['first_slice']}+{e['chunk_offset']}: {chunk[:4]!r}")
    raw = chunk[4:]
    if e["encrypted"]:
        raise RuntimeError("chunk is ARC4-encrypted (installer password) — not supported")
    if e["compressed"]:
        raw = decompress_chunk(comp, raw)
    data = raw[e["file_suboffset"]:e["file_suboffset"] + e["file_size"]]
    if len(data) != e["file_size"]:
        raise ValueError(f"short read: {len(data)} of {e['file_size']}")
    if e["call_filtered"]:
        data = exefilter_5309(data)
    if verify:
        import hashlib
        got = hashlib.sha1(data).digest()
        if got != e["sha1"]:
            raise ValueError(f"sha1 mismatch: {got.hex()} vs {e['sha1'].hex()}")
    return data

def slice_data(idx):
    if idx not in _slices:
        raw = open(SLICES[idx], "rb").read()
        assert raw[:8] == b"idska32\x1a", "bad slice magic"
        assert struct.unpack_from("<I", raw, 8)[0] == len(raw), "size mismatch"
        _slices[idx] = raw
    return _slices[idx]

def read_chunk(first, last, off, size):
    """Read `size` bytes of chunk stream starting at off in slice[first], continuing
    at offset 12 of each following slice."""
    parts = []
    cur = first
    while True:
        sl = slice_data(cur)
        if cur == first:
            end = len(sl)
            parts.append(sl[off:min(off + size, end)])
            got = min(size, end - off)
        else:
            end = len(sl)
            parts.append(sl[12:12 + (size - got)])
            got += end - 12
            if got >= size: break
        if got >= size: break
        cur += 1
    return b"".join(parts)

# ---------------------------------------------------------------- main
def main():
    exe = open(EXE, "rb").read()
    idx = exe.rfind(b"Inno Setup Setup Data (5.4.2)")
    print("setup-0 at", idx)
    r = R(exe, idx + 64)

    blocks = []
    while True:
        b = read_block(r)
        if b is None: break
        blocks.append(b)
    print("blocks:", [len(b) for b in blocks])
    stream1 = R(blocks[0])                          # header + entries (+ wizard images)
    stream2 = R(blocks[1])                          # data entries (318 x 74B)

    h = load_header(stream1)
    tail = load_header_tail(stream1)
    print("compression:", tail["compression"], "(3=lzma1 4=lzma2)")
    print("counts:", {k: h[k] for k in h if k.endswith("_count")})
    print("app:", h["app_name"], h["app_version"], "dir:", h["default_dir_name"])

    langs = [load_language(stream1) for _ in range(h["lang_count"])]
    for l in langs: print("lang:", l["name"], l["lang_name"], "cp", l["codepage"])
    for _ in range(h["msg_count"]): load_message(stream1)
    for _ in range(h["perm_count"]): stream1.str_()
    for _ in range(h["type_count"]): load_type(stream1)
    for _ in range(h["comp_count"]): load_component(stream1)
    for _ in range(h["task_count"]): load_task(stream1)
    for _ in range(h["dir_count"]): load_directory(stream1)
    files = [load_file(stream1) for _ in range(h["file_count"])]
    for _ in range(h["icon_count"]): load_icon(stream1)
    for _ in range(h["ini_count"]): load_ini(stream1)
    for _ in range(h["reg_count"]): load_registry(stream1)
    for _ in range(h["del_count"]): load_delete(stream1)
    for _ in range(h["uninsdel_count"]): load_delete(stream1)
    for _ in range(h["run_count"]): load_run(stream1)
    for _ in range(h["uninsrun_count"]): load_run(stream1)
    # wizard images: 2 x binary_string; decompressor dll not present for LZMA2
    stream1.str_(); stream1.str_()
    print("stream1 leftover:", len(stream1.d) - stream1.p, "bytes")

    data_entries = [load_data_entry(stream2) for _ in range(h["data_count"])]
    print("data entries:", len(data_entries))

    # ---- map files -> data entries, list interesting ones
    # ---- list ALL files; extract the Bin folder + key files ----
    import hashlib
    print("\n=== all file destinations (319) ===")
    for f in files:
        print("  ", f["dest"].decode("latin1", "replace"), "loc", f["location"], "type", f["type"])

    os.makedirs(OUTDIR, exist_ok=True)
    ok, fail = 0, []
    for f in files:
        dest = f["dest"].decode("latin1", "replace")
        if f["location"] == 4294967295:
            continue
        low = dest.lower()
        want = ("\\bin\\" in low.lower() or low.endswith("\\creatures.dat")
                or "entitiesmp" in low or "engine" in low and ".dll" in low)
        if not want:
            continue
        loc = data_entries[f["location"]]
        try:
            data = extract_file(loc, tail["compression"])
            rel = dest.replace("{app}\\", "").replace("\\", "/")
            out = os.path.join(OUTDIR, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, "wb").write(data)
            print(f"  EXTRACTED {rel}  {len(data):,} B  sha1={loc['sha1'][:6].hex()}...  filter={loc['call_filtered']}")
            ok += 1
        except Exception as ex:
            fail.append((dest, str(ex)))
            print(f"  FAIL {dest}: {ex}")
    print(f"\nextracted={ok} failed={len(fail)}")
    return files, data_entries, h, tail

if __name__ == "__main__":
    main()
