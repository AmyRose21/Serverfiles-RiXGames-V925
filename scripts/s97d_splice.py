#!/usr/bin/env python3
"""s97d: SPLICE the panel v2 rework into rixgm.cpp (v1.11-fase7b -> v2.0-fase8).

Every replacement asserts the anchor appears EXACTLY once - a mismatch
aborts without writing. The fragments live in work/s97/frag_panel_*.cpp."""
import sys

SRC = "/home/z/my-project/Serverfiles-RiXGames-V925/work/s80/RiXGM/src/rixgm.cpp"
FRAG_CORE = "/home/z/my-project/work/s97/frag_panel_core.cpp"
FRAG_PROC = "/home/z/my-project/work/s97/frag_panel_proc.cpp"
FRAG_GUI  = "/home/z/my-project/work/s97/frag_panel_gui.cpp"

src = open(SRC, encoding="utf-8").read()
frag_core = open(FRAG_CORE, encoding="utf-8").read()
frag_proc = open(FRAG_PROC, encoding="utf-8").read()
frag_gui  = open(FRAG_GUI,  encoding="utf-8").read()

def rep(old, new, tag, count=1):
    global src
    n = src.count(old)
    assert n == count, f"{tag}: anchor found {n}x (expected {count})"
    src = src.replace(old, new)
    print(f"  ok  {tag}")

# --- 1. version bump ---------------------------------------------------------
rep('#define RIXGM_VERSION  "1.11-fase7b"',
    '#define RIXGM_VERSION  "2.0-fase8"', "1 version")

# --- 2. creature quick-favorites config (4 slots) ----------------------------
rep("""// FASE 6c (S94): RUNTIME GM-ONLY PATCHES ([runtime] in RiXGM.ini).""",
    """// S97 (fase 8): panel quick-favorites (page Criaturas, one click =
// fill the field + spawn). Defaults: the two crash-fixed bulls + two
// classics - all four overridable in [creatures] of RiXGM.ini.
static int  cfg_favId[4]         = { 142, 143, 7, 4 };
static char cfg_favName[4][32]   = { "Alistar", "Blackstar", "Taurus",
                                     "Golem" };

// FASE 6c (S94): RUNTIME GM-ONLY PATCHES ([runtime] in RiXGM.ini).""",
    "2 cfg_fav")

# --- 3. new control ids + RTOP_FREEROOM --------------------------------------
rep("""#define RIXP_ID_ROOMOPTS  2200   // STATIC: live room-options readout""",
    """#define RIXP_ID_ROOMOPTS  2200   // STATIC: live room-options readout
// S97 (fase 8): panel v2 - nav rail, quick favorites, one-click presets
#define RIXP_BTN_FREEROOM 2205   // SALA: limit 3 + no restrictions + 1-99
#define RIXP_BTN_LVL9999  2206   // SALA: level preset 99-99 (GM-only room)
#define RIXP_BTN_NAV      2210   // nav rail COMANDOS/CRIATURAS/SALA/PARCHES/CHAT
#define RIXP_BTN_FAV      2220   // quick favorites (fav1..fav4)""",
    "3 ids")

rep("""    RTOP_TOGGLE_JOIN = 10,  // S96: toggle g_rtPatches[4]+[5] live together
};""",
    """    RTOP_TOGGLE_JOIN = 10,  // S96: toggle g_rtPatches[4]+[5] live together
    RTOP_FREEROOM    = 11,  // S97: limit 3 + all restrictions off + lvl 1-99
};""",
    "3b RTOP_FREEROOM")

rep("""    case RTOP_TOGGLE_JOIN: RixRtToggleLive(4);
                           RixRtToggleLive(5); break;
    default: break;""",
    """    case RTOP_TOGGLE_JOIN: RixRtToggleLive(4);
                           RixRtToggleLive(5); break;
    case RTOP_FREEROOM:   // S97: the "Sala libre" one-click preset
        RixOpForceLimit3();               // creature limit -> 3
        RixOpApplyRoomByte(1, 0);         // NoSummon  -> off
        RixOpApplyRoomByte(2, 0);         // NoPotion  -> off
        RixOpApplyRoomByte(3, 0);         // NoAdvWeap -> off
        RixOpApplyRoomByte(4, 0);         // NoRandom  -> off
        RixOpApplyLevelLimit(1, 99);      // level     -> 1-99
        LogLine("sala libre: limite 3, sin NoSummon/NoPotion/NoAdvWeap/"
                "NoRandom, nivel 1-99 (todo local, ver LEEME)");
        break;
    default: break;""",
    "3c drain FREEROOM")

# --- 4. panel globals (fonts/brushes/page state) -----------------------------
rep("""static HFONT  g_fntPanel      = NULL;
static HFONT  g_fntPanelTitle = NULL;
static HBRUSH g_hbrPanelBg    = NULL;
static HBRUSH g_hbrPanelEditBg= NULL;""",
    """static HFONT  g_fntPanel      = NULL;
static HFONT  g_fntPanelTitle = NULL;
static HFONT  g_fntPanelBig   = NULL;   // S97: the painted header title
static HFONT  g_fntPanelSmall = NULL;   // S97: labels / status lines
static HFONT  g_fntPanelSect  = NULL;   // S97: section headers (bold)
static HBRUSH g_hbrPanelBg    = NULL;
static HBRUSH g_hbrPanelEditBg= NULL;
static HBRUSH g_hbrUiDeep     = NULL;   // S97: header/status band brush
static HBRUSH g_hbrUiRail     = NULL;   // S97: nav rail brush
static HBRUSH g_hbrUiGold     = NULL;   // S97: accent (header line, nav bar)
static HBRUSH g_hbrUiBrd      = NULL;   // S97: flat borders (edits, bands)
static int    g_iLiveGt      = -1;      // S97: live GAMETYPE (SALA highlight)
static int    g_iLiveKind    = -1;      // S97: live room KIND""",
    "4 globals")

# --- 5. the theme palette ----------------------------------------------------
rep("""static const COLORREF kPanelClrBg     = RGB(15, 16, 21);
static const COLORREF kPanelClrText   = RGB(212, 218, 228);
static const COLORREF kPanelClrEditBg = RGB(30, 33, 42);""",
    """static const COLORREF kPanelClrBg     = RGB(22, 26, 35);    // #161A23
static const COLORREF kPanelClrText   = RGB(232, 234, 240);  // #E8EAF0
static const COLORREF kPanelClrEditBg = RGB(30, 36, 48);     // #1E2430
// S97 (fase 8): the v2 flat theme (dark blue-gray + Rakion gold)
static const COLORREF kUiDeep       = RGB(13, 16, 23);     // header/status
static const COLORREF kUiRail       = RGB(16, 19, 26);     // nav rail
static const COLORREF kUiCard       = RGB(42, 50, 66);     // button normal
static const COLORREF kUiCardBrd    = RGB(64, 74, 94);     // borders
static const COLORREF kUiPrimary    = RGB(176, 118, 34);   // primary fill
static const COLORREF kUiPrimaryHi  = RGB(232, 163, 61);   // gold accent
static const COLORREF kUiDanger     = RGB(148, 52, 66);    // danger fill
static const COLORREF kUiDangerBrd  = RGB(184, 78, 96);
static const COLORREF kUiOn         = RGB(38, 110, 70);    // toggle ON
static const COLORREF kUiOnBrd      = RGB(56, 150, 95);
static const COLORREF kUiOff        = RGB(52, 58, 70);     // toggle OFF
static const COLORREF kUiErr        = RGB(150, 60, 60);    // toggle ERR
static const COLORREF kUiErrBrd     = RGB(190, 82, 82);
static const COLORREF kUiMuted      = RGB(150, 158, 175);  // labels
static const COLORREF kUiGold       = RGB(232, 163, 61);   // accent text
static const COLORREF kUiInfo       = RGB(165, 180, 205);  // status lines
static const COLORREF kUiText       = RGB(232, 234, 240);  // = kPanelClrText""",
    "5 palette")

# --- 6. the panel v2 core (struct+table+helpers) before the button dispatch --
rep("""// --- button dispatch ---------------------------------------------------------

static void RixpOnButton(int id)""",
    frag_core + """
// --- button dispatch ---------------------------------------------------------

static void RixpOnButton(int id)""",
    "6 panel core")

# --- 7. slim SPAWN case + the new nav/fav/preset cases -----------------------
rep("""    // -- FASE 5 (S91): creatures --
    case RIXP_BTN_SPAWN:
    case RIXP_BTN_SPAWN3: {
        if (!cfg_creaturesOn) {
            RixpStatus("criaturas desactivadas ([creatures] enabled=0)");
            break;
        }
        if (!RixRefreshCreatureApi(true)) {      // S92: live re-check
            RixpStatus("api incompleta: falta %s", RixCreatureApiMissing());
            break;
        }
        char cbuf[64];
        RixpGetEdit(RIXP_ID_CREATURE, cbuf, sizeof(cbuf));
        int cid = cbuf[0] ? atoi(cbuf) : cfg_creatureSlot;
        if (cid < 0) { RixpStatus("id invalido"); break; }
        int cnt = (id == RIXP_BTN_SPAWN3) ? cfg_creatureMax : cfg_creatureCount;
        if (RixQueueSpawn(RixCreatureSlotFromId(cid), cnt))
            RixpStatus("invocacion en cola: slot %d x%d (se ejecuta en el "
                       "hilo del juego, 1 frame)",
                       RixCreatureSlotFromId(cid), cnt);
        else
            RixpStatus("ya hay una invocacion pendiente (espera 1 frame)");
        break;
    }""",
    """    // -- FASE 5 (S91): creatures (S97: executor extracted to RixpDoSpawn,
    //    shared with the quick favorites - same checks, same wording) --
    case RIXP_BTN_SPAWN:
    case RIXP_BTN_SPAWN3: {
        char cbuf[64];
        RixpGetEdit(RIXP_ID_CREATURE, cbuf, sizeof(cbuf));
        int cid = cbuf[0] ? atoi(cbuf) : cfg_creatureSlot;
        RixpDoSpawn(cid, (id == RIXP_BTN_SPAWN3) ? cfg_creatureMax
                                                 : cfg_creatureCount);
        break;
    }
    // -- S97 (fase 8): the nav rail + creature quick favorites --
    case RIXP_BTN_NAV + 0:
    case RIXP_BTN_NAV + 1:
    case RIXP_BTN_NAV + 2:
    case RIXP_BTN_NAV + 3:
    case RIXP_BTN_NAV + 4:
        RixpSetPage(id - RIXP_BTN_NAV);
        RixpStatus("menu: %s", kPanelPageNames[id - RIXP_BTN_NAV]);
        break;
    case RIXP_BTN_FAV + 0:
    case RIXP_BTN_FAV + 1:
    case RIXP_BTN_FAV + 2:
    case RIXP_BTN_FAV + 3: {
        int fi = id - RIXP_BTN_FAV;
        if (fi < 0 || fi > 3) break;
        char fb[16];
        snprintf(fb, sizeof(fb), "%d", cfg_favId[fi]);
        fb[sizeof(fb) - 1] = 0;
        SetDlgItemTextA(g_hPanel, RIXP_ID_CREATURE, fb);
        RixpDoSpawn(cfg_favId[fi], cfg_creatureCount);
        break;
    }
    case RIXP_BTN_FREEROOM:
        if (RixQueueRtOp(RTOP_FREEROOM))
            RixpStatus("sala libre: limite 3 + sin restricciones + nivel "
                       "1-99, en cola (1 frame, hilo del juego)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_LVL9999:
        if (RixQueueRtOp(RTOP_LEVELLIMIT | (99 << 8) | (99 << 16)))
            RixpStatus("nivel sala -> 99-99 (solo GM) en cola (records "
                       "[258]/[259] + FI)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;""",
    "7 spawn+nav+fav cases")

# --- 8. RixpRefreshRt: feed the live-mode highlight ---------------------------
rep("""        HWND ho = GetDlgItem(g_hPanel, RIXP_ID_ROOMOPTS);
        if (ho) SetWindowTextA(ho, ro);
    }
}""",
    """        HWND ho = GetDlgItem(g_hPanel, RIXP_ID_ROOMOPTS);
        if (ho) SetWindowTextA(ho, ro);
    }
    // S97: feed the SALA-page live highlight (gold ring on the current
    // kind/gametype). Repaint the mode buttons ONLY on value change.
    g_iLiveGt = gt; g_iLiveKind = kind;
    static int s_lastGt = -2, s_lastKind = -2;
    if (gt != s_lastGt || kind != s_lastKind) {
        s_lastGt = gt; s_lastKind = kind;
        static const int kModeIds[10] = {
            RIXP_BTN_KIND0, RIXP_BTN_KIND1, RIXP_BTN_KIND2, RIXP_BTN_KIND3,
            RIXP_BTN_GT1, RIXP_BTN_GT2, RIXP_BTN_GT3, RIXP_BTN_GT4,
            RIXP_BTN_GT7, RIXP_BTN_GT9 };
        for (int i = 0; i < 10; ++i) {
            HWND hm = GetDlgItem(g_hPanel, kModeIds[i]);
            if (hm) InvalidateRect(hm, NULL, FALSE);
        }
    }
}""",
    "8 refresh live-mode")

# --- 9. replace the window procedure -----------------------------------------
i0 = src.index("// --- window procedure")
i1 = src.index("// --- the panel control table")
src = src[:i0] + frag_proc + "\n\n" + src[i1:]
print("  ok  9 window proc replaced")

# --- 10. drop the old control table (moved into the core fragment) -----------
i0 = src.index("// --- the panel control table")
i1 = src.index("// --- the GUI thread")
src = src[:i0] + (
"// (S97: the control table + page logic moved ABOVE, before the button\n"
"// dispatch - RixpOnButton and the window proc both need RixpFindCtrl.)\n\n"
) + src[i1:]
print("  ok  10 old table dropped")

# --- 11. replace the GUI thread ----------------------------------------------
i0 = src.index("// --- the GUI thread")
i1 = src.index("    LogLine(\"panel: hilo GUI terminado\");\n    return 0;\n}")
i1 = src.index("}", i1) + 1
src = src[:i0] + frag_gui + src[i1:]
print("  ok  11 gui thread replaced")

# --- 12. LoadConfig: the favorites --------------------------------------------
rep("""    if (cfg_creatureMax < 1)   cfg_creatureMax   = 1;
    if (cfg_creatureMax   > 9) cfg_creatureMax   = 9;""",
    """    if (cfg_creatureMax < 1)   cfg_creatureMax   = 1;
    if (cfg_creatureMax   > 9) cfg_creatureMax   = 9;
    // S97: the panel quick-favorites (page Criaturas)
    {
        static const char* kFavKeys[4] = { "fav1", "fav2", "fav3", "fav4" };
        static const int   kFavDefId[4] = { 142, 143, 7, 4 };
        static const char* kFavDefNm[4] = { "Alistar", "Blackstar",
                                            "Taurus", "Golem" };
        for (int i = 0; i < 4; ++i) {
            char keyId[16], keyNm[16];
            snprintf(keyId, sizeof(keyId), "%s_id", kFavKeys[i]);
            snprintf(keyNm, sizeof(keyNm), "%s_name", kFavKeys[i]);
            keyId[15] = 0; keyNm[15] = 0;
            cfg_favId[i] = (int)GetPrivateProfileIntA("creatures", keyId,
                                                      kFavDefId[i], ini);
            GetPrivateProfileStringA("creatures", keyNm, kFavDefNm[i],
                                     cfg_favName[i], sizeof(cfg_favName[i]),
                                     ini);
            if (cfg_favId[i] < 0) cfg_favId[i] = kFavDefId[i];
            cfg_favName[i][31] = 0;
        }
    }""",
    "12 LoadConfig favorites")

# --- 13. the ALREADY messages mention v51 now ---------------------------------
rep('''        p->state = RT_ALREADY;
        LogLine("rt %s YA ACTIVO a nivel de ARCHIVO en %s+0x%X: tienes el "
                "parche S92/S93 instalado como archivo - recomendado volver "
                "al archivo ORIGINAL y dejar que RiXGM lo aplique en memoria "
                "(funcion igual, pero solo para ti)",
                p->tag, modName, p->rva);''',
    '''        p->state = RT_ALREADY;
        LogLine("rt %s YA ACTIVO a nivel de ARCHIVO en %s+0x%X: tienes un "
                "parche de archivo puesto (v49/v50/LIMITE3 o el v51-BULLFIX). "
                "Para los parches GM vuelve al archivo ORIGINAL y deja que "
                "RiXGM los aplique en memoria (solo para ti); el v51-BULLFIX "
                "puede quedarse: es un fix de crash, no una funcion GM",
                p->tag, modName, p->rva);''',
    "13a ALREADY apply msg")

rep('''    case RT_ALREADY: return "ya activo ARCHIVO (v49/v50/LIMITE3 - vuelve al original)";''',
    '''    case RT_ALREADY: return "ya activo ARCHIVO (v49/v50/LIMITE3/v51-BULLFIX)";''',
    "13b ALREADY state name")

rep('''        LogLine("rt %s: activo a nivel ARCHIVO (v49/v50/LIMITE3) - para "
                "apagarlo restaura el archivo original", p->tag);''',
    '''        LogLine("rt %s: activo a nivel ARCHIVO (v49/v50/LIMITE3/v51) - "
                "para apagarlo restaura el archivo original", p->tag);''',
    "13c ALREADY toggle msg")

# --- 14. /rix help line --------------------------------------------------------
rep('''    RixReply("panel [on|off] - ventana GM (FASE 4, tecla INSERT)");''',
    '''    RixReply("panel [on|off] - ventana GM v2: 5 paginas (tecla INSERT)");''',
    "14 help line")

open(SRC, "w", encoding="utf-8").write(src)
print(f"\nspliced OK -> {SRC} ({len(src)} bytes)")
