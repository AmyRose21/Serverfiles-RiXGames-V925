// --- S97 (fase 8): PANEL v2 - nav rail + pages + owner-draw flat theme ------
//
// The v1 panel was one 352x796 column of 70+ controls ("simplona"). v2 is a
// real menu: a painted header band, a LEFT NAV RAIL with 5 sections, a
// content area with per-page groups, a sticky Jugador/Texto bar (the fields
// every template needs, visible on all pages) and a live status band at the
// bottom. Every button is BS_OWNERDRAW: flat rounded rect, category colors
// (normal/primary/danger/toggle-state/nav), pressed state, focus dots, and
// the LIVE mode buttons (Sala/Juego) highlight the current value.
//
// Layout constants (client area 660 x 600):
//   header  y 0..56   | rail x 0..132, y 56..510 | content x 140..652
//   status  y 510..600 (4 live lines)
// Pages: 1 Comandos, 2 Criaturas, 3 Sala, 4 Parches, 5 Chat y avisos.
// Page 0 = always visible (sticky bar + status band).
struct RixpCtrl
{
    const char* cls;      // "STATIC" | "EDIT" | "BUTTON"
    const char* text;
    DWORD ex;             // CreateWindowEx style
    DWORD style;          // class style (WS_CHILD|WS_VISIBLE added in code)
    int   x, y, w, h;
    int   id;
    char  page;           // 0 = sticky/status (always), 1..5 = nav pages
    char  kind;           // buttons 0 normal 1 primary 2 danger 3 toggle 4 nav
                          // statics 5 section 6 label 7 note; edit 0
};

#define kRixpW      660     // client width
#define kRixpH      600     // client height
#define kRixpHdrH   56      // header band height
#define kRixpRailW  132     // nav rail width
#define kRixpStatY  510     // status band top

static const RixpCtrl kPanelCtrls[] = {
    // ---- sticky bar (page 0): the two fields every template uses --------
    { "STATIC", "JUGADOR  ·  objetivo de moderacion (asiento 0-15 o nombre)",
      0, 0, 152, 64, 248, 14, 3020, 0, 6 },
    { "EDIT",   "", 0, ES_AUTOHSCROLL, 152, 80, 248, 24, RIXP_ID_TARGET, 0, 0 },
    { "STATIC", "TEXTO  ·  avisos, anuncios y plantillas %s",
      0, 0, 420, 64, 224, 14, 3021, 0, 6 },
    { "EDIT",   "", 0, ES_AUTOHSCROLL, 420, 80, 224, 24, RIXP_ID_TEXT, 0, 0 },
    // ---- status band (page 0): the 4 live lines ------------------------
    { "STATIC", "listo",                       0, 0, 148, 516, 496, 18, RIXP_ID_STATUS,     0, 7 },
    { "STATIC", "Contexto de envio: -",        0, 0, 148, 538, 496, 18, RIXP_ID_CTX,        0, 7 },
    { "STATIC", "sala: -",                     0, 0, 148, 560, 496, 18, RIXP_ID_ROOMSTATE,  0, 7 },
    { "STATIC", "sala-opts: -",                0, 0, 148, 582, 496, 18, RIXP_ID_ROOMOPTS,   0, 7 },
    // ---- nav rail (page 0, owner-draw) ----------------------------------
    { "BUTTON", "COMANDOS",   0, BS_OWNERDRAW,   6,  72, 120, 46, RIXP_BTN_NAV + 0, 0, 4 },
    { "BUTTON", "CRIATURAS",  0, BS_OWNERDRAW,   6, 126, 120, 46, RIXP_BTN_NAV + 1, 0, 4 },
    { "BUTTON", "SALA",       0, BS_OWNERDRAW,   6, 180, 120, 46, RIXP_BTN_NAV + 2, 0, 4 },
    { "BUTTON", "PARCHES",    0, BS_OWNERDRAW,   6, 234, 120, 46, RIXP_BTN_NAV + 3, 0, 4 },
    { "BUTTON", "CHAT",       0, BS_OWNERDRAW,   6, 288, 120, 46, RIXP_BTN_NAV + 4, 0, 4 },
    // ---- PAGE 1: COMANDOS ------------------------------------------------
    { "STATIC", "COMANDOS GM v925", 0, 0, 152, 124, 300, 16, 3004, 1, 5 },
    { "BUTTON", "Observador",       0, BS_OWNERDRAW, 152, 146, 116, 32, RIXP_BTN_OBSERVER, 1, 0 },
    { "BUTTON", "Clase+ (avanzar)", 0, BS_OWNERDRAW, 272, 146, 116, 32, RIXP_BTN_ADVANCE,  1, 0 },
    { "BUTTON", "AddBot",           0, BS_OWNERDRAW, 392, 146, 116, 32, RIXP_BTN_ADDBOT,   1, 0 },
    { "BUTTON", "Info sala",        0, BS_OWNERDRAW, 512, 146, 116, 32, RIXP_BTN_ROOMINFO, 1, 0 },
    { "STATIC", "MODERACION", 0, 0, 152, 194, 300, 16, 3005, 1, 5 },
    { "BUTTON", "Kick",      0, BS_OWNERDRAW, 152, 216, 116, 32, RIXP_BTN_KICK,      1, 2 },
    { "BUTTON", "Ban",       0, BS_OWNERDRAW, 272, 216, 116, 32, RIXP_BTN_BAN,       1, 2 },
    { "BUTTON", "Silenciar", 0, BS_OWNERDRAW, 392, 216, 116, 32, RIXP_BTN_MUTE,      1, 2 },
    { "BUTTON", "Sin criaturas",      0, BS_OWNERDRAW, 152, 256, 236, 32, RIXP_BTN_NOCELL,     1, 0 },
    { "BUTTON", "Permitir criaturas", 0, BS_OWNERDRAW, 396, 256, 232, 32, RIXP_BTN_ALLOWCELL,  1, 0 },
    { "STATIC", "COMANDO LIBRE  ·  se envia tal cual al server",
      0, 0, 152, 304, 440, 16, 3007, 1, 5 },
    { "EDIT",   "", 0, ES_AUTOHSCROLL, 152, 326, 352, 24, RIXP_ID_CUSTOM, 1, 0 },
    { "BUTTON", "Enviar", 0, BS_OWNERDRAW, 516, 322, 112, 32, RIXP_BTN_CUSTOM, 1, 1 },
    { "STATIC", "MANTENIMIENTO", 0, 0, 152, 372, 300, 16, 3015, 1, 5 },
    { "BUTTON", "Recargar ini", 0, BS_OWNERDRAW, 152, 394, 116, 32, RIXP_BTN_RELOAD, 1, 0 },
    { "BUTTON", "Prueba popup", 0, BS_OWNERDRAW, 272, 394, 116, 32, RIXP_BTN_TEST,   1, 0 },
    { "BUTTON", "Ocultar",     0, BS_OWNERDRAW, 392, 394, 116, 32, RIXP_BTN_HIDE,    1, 0 },
    // ---- PAGE 2: CRIATURAS ----------------------------------------------
    { "STATIC", "INVOCAR CRIATURA  ·  en partida (tecla F10)",
      0, 0, 152, 124, 440, 16, 3008, 2, 5 },
    { "STATIC", "SLOT / ID  ·  DataSetup\\creaturelist.txt",
      0, 0, 152, 150, 220, 14, 3009, 2, 6 },
    { "EDIT",   "156", 0, ES_AUTOHSCROLL, 152, 166, 120, 24, RIXP_ID_CREATURE, 2, 0 },
    { "BUTTON", "Invocar",    0, BS_OWNERDRAW, 296, 162, 160, 36, RIXP_BTN_SPAWN,  2, 1 },
    { "BUTTON", "Invocar x3", 0, BS_OWNERDRAW, 472, 162, 156, 36, RIXP_BTN_SPAWN3, 2, 1 },
    { "STATIC", "ACCESOS RAPIDOS  ·  un clic = invoca", 0, 0, 152, 216, 440, 16, 3016, 2, 5 },
    { "BUTTON", "Alistar",   0, BS_OWNERDRAW, 152, 238, 116, 36, RIXP_BTN_FAV + 0, 2, 0 },
    { "BUTTON", "Blackstar", 0, BS_OWNERDRAW, 272, 238, 116, 36, RIXP_BTN_FAV + 1, 2, 0 },
    { "BUTTON", "Taurus",    0, BS_OWNERDRAW, 392, 238, 116, 36, RIXP_BTN_FAV + 2, 2, 0 },
    { "BUTTON", "Golem",     0, BS_OWNERDRAW, 512, 238, 116, 36, RIXP_BTN_FAV + 3, 2, 0 },
    { "STATIC", "AYUDA", 0, 0, 152, 290, 300, 16, 3017, 2, 5 },
    { "STATIC",
      "Ids en DataSetup\\creaturelist.txt: 0=Nak 1=Panzer 4=Golem 7=Taurus\n"
      "10=MasterGolem 11=GoldGolem ... 142=Alistar 143=Blackstar.\n"
      "En partida: F10 invoca el id del campo (tambien fuera del panel).\n"
      "Invocar x3 = 3 criaturas del tiron (tope [creatures] max).",
      0, 0, 152, 310, 476, 64, 3018, 2, 7 },
    { "STATIC", "default=156 · cuenta=1 · tope=3 ([creatures] en RiXGM.ini)",
      0, 0, 152, 380, 476, 16, 3019, 2, 7 },
    { "STATIC",
      "Alistar / Blackstar / Bull: la clase base del EntitiesMP viene rota de\n"
      "fabrica (crash al verlos). FixBulls ON (pagina PARCHES) lo cura en tu\n"
      "cliente; el archivo entitiesmp-v51-BULLFIX.dll lo cura en TODOS.",
      0, 0, 152, 404, 476, 52, 3025, 2, 7 },
    // ---- PAGE 3: SALA -----------------------------------------------------
    { "STATIC", "MODO DE SALA", 0, 0, 152, 124, 300, 16, 3011, 3, 5 },
    { "BUTTON", "Normal",  0, BS_OWNERDRAW, 152, 146, 116, 32, RIXP_BTN_KIND0, 3, 0 },
    { "BUTTON", "Basico",  0, BS_OWNERDRAW, 272, 146, 116, 32, RIXP_BTN_KIND1, 3, 0 },
    { "BUTTON", "SUPER",   0, BS_OWNERDRAW, 392, 146, 116, 32, RIXP_BTN_KIND2, 3, 0 },
    { "BUTTON", "Amistad", 0, BS_OWNERDRAW, 512, 146, 116, 32, RIXP_BTN_KIND3, 3, 0 },
    { "STATIC", "MODO DE JUEGO", 0, 0, 152, 194, 300, 16, 3012, 3, 5 },
    { "BUTTON", "Golem", 0, BS_OWNERDRAW, 152, 216, 74, 32, RIXP_BTN_GT1, 3, 0 },
    { "BUTTON", "DM",    0, BS_OWNERDRAW, 230, 216, 74, 32, RIXP_BTN_GT2, 3, 0 },
    { "BUTTON", "x2",    0, BS_OWNERDRAW, 308, 216, 74, 32, RIXP_BTN_GT3, 3, 0 },
    { "BUTTON", "Boss",  0, BS_OWNERDRAW, 386, 216, 74, 32, RIXP_BTN_GT4, 3, 0 },
    { "BUTTON", "Stage", 0, BS_OWNERDRAW, 464, 216, 84, 32, RIXP_BTN_GT7, 3, 0 },
    { "BUTTON", "Zombie",0, BS_OWNERDRAW, 552, 216, 76, 32, RIXP_BTN_GT9, 3, 0 },
    { "STATIC", "OPCIONES DE SALA  ·  records del dialogo (visual-local)",
      0, 0, 152, 264, 460, 16, 3013, 3, 5 },
    { "BUTTON", "Limite: ?",    0, BS_OWNERDRAW, 152, 286, 116, 32, RIXP_BTN_ROLIMIT,  3, 3 },
    { "BUTTON", "NoSummon: ?",  0, BS_OWNERDRAW, 272, 286, 116, 32, RIXP_BTN_ROSUMMON, 3, 3 },
    { "BUTTON", "NoPotion: ?",  0, BS_OWNERDRAW, 392, 286, 116, 32, RIXP_BTN_ROPOTION, 3, 3 },
    { "BUTTON", "NoAdvWeap: ?", 0, BS_OWNERDRAW, 512, 286, 116, 32, RIXP_BTN_ROADVW,   3, 3 },
    { "BUTTON", "NoRandom: ?",  0, BS_OWNERDRAW, 152, 326, 116, 32, RIXP_BTN_RORANDOM, 3, 3 },
    { "BUTTON", "Forzar limite 3", 0, BS_OWNERDRAW, 272, 326, 236, 32, RIXP_BTN_FORCEL3, 3, 1 },
    { "BUTTON", "Sala libre", 0, BS_OWNERDRAW, 512, 326, 116, 32, RIXP_BTN_FREEROOM, 3, 1 },
    { "STATIC", "LIMITE DE NIVEL  ·  presets del record",
      0, 0, 152, 374, 460, 16, 3014, 3, 5 },
    { "BUTTON", "1-50 Beginner", 0, BS_OWNERDRAW, 152, 396, 116, 32, RIXP_BTN_LVL150,  3, 0 },
    { "BUTTON", "1-99 Free War", 0, BS_OWNERDRAW, 272, 396, 116, 32, RIXP_BTN_LVL199,  3, 0 },
    { "BUTTON", "51-99 Advance", 0, BS_OWNERDRAW, 392, 396, 116, 32, RIXP_BTN_LVL5199, 3, 0 },
    { "BUTTON", "99-99 Solo GM", 0, BS_OWNERDRAW, 512, 396, 116, 32, RIXP_BTN_LVL9999, 3, 0 },
    { "STATIC",
      "Los presets escriben el record de la sala (MinLevel/MaxLevel) y su\n"
      "espejo en FieldInfo: creal la sala DESPUES de ponerlos y la lista\n"
      "mostrara el rango. \"Entrar sin limite\" esta en la pagina PARCHES.",
      0, 0, 152, 440, 476, 48, 3026, 3, 7 },
    // ---- PAGE 4: PARCHES --------------------------------------------------
    { "STATIC", "PARCHES EN MEMORIA  ·  GM-ONLY (solo tu cliente)",
      0, 0, 152, 124, 460, 16, 3010, 4, 5 },
    { "BUTTON", "Salas: ?",   0, BS_OWNERDRAW, 152, 146, 150, 32, RIXP_BTN_RTGATE,  4, 3 },
    { "STATIC",   "Invocar con 1/2/3 en salas sin criaturas (Zombie Hunt).",
      0, 0, 318, 150, 310, 26, 3030, 4, 7 },
    { "BUTTON", "Efectos: ?", 0, BS_OWNERDRAW, 152, 186, 150, 32, RIXP_BTN_RTCLEAR, 4, 3 },
    { "STATIC",   "Los stages ya no borran tus criaturas (chaosdungeon, eventstage...).",
      0, 0, 318, 190, 310, 26, 3031, 4, 7 },
    { "BUTTON", "Limite3: ?", 0, BS_OWNERDRAW, 152, 226, 150, 32, RIXP_BTN_RTLIMIT, 4, 3 },
    { "STATIC",   "El dialogo de crear sala abre con limite 3 por defecto.",
      0, 0, 318, 230, 310, 26, 3032, 4, 7 },
    { "BUTTON", "FixBulls: ?", 0, BS_OWNERDRAW, 152, 266, 150, 32, RIXP_BTN_BULLS, 4, 3 },
    { "STATIC",   "Cura el crash Alistar/Blackstar/Bull (clase rota de fabrica).",
      0, 0, 318, 270, 310, 26, 3033, 4, 7 },
    { "BUTTON", "Entrar: ?", 0, BS_OWNERDRAW, 152, 306, 150, 32, RIXP_BTN_JOIN, 4, 3 },
    { "STATIC",   "Entrar a salas fuera de tu nivel (join_gate + avanzado).",
      0, 0, 318, 310, 310, 26, 3034, 4, 7 },
    { "STATIC",
      "Cada parche vive SOLO en tu cliente: los demas jugadores siguen\n"
      "stock (RiXGM = hack solo-GM). Excepcion: FixBulls existe como parche\n"
      "de ARCHIVO (entitiesmp-v51-BULLFIX.dll) recomendado para TODOS los\n"
      "clientes: cura el crash de Alistar/Blackstar/Bull tambien en stages\n"
      "y en las maquinas de los demas. Los toggles se aplican en el hilo\n"
      "del juego (1 frame despues, sin carreras).",
      0, 0, 152, 352, 476, 100, 3029, 4, 7 },
    // ---- PAGE 5: CHAT -----------------------------------------------------
    { "STATIC", "AVISOS  ·  usan el campo TEXTO (arriba)", 0, 0, 152, 124, 440, 16, 3006, 5, 5 },
    { "BUTTON", "Aviso (canal)", 0, BS_OWNERDRAW, 152, 146, 236, 36, RIXP_BTN_AVISO,    5, 1 },
    { "BUTTON", "Aviso server",  0, BS_OWNERDRAW, 398, 146, 230, 36, RIXP_BTN_SRVAVISO, 5, 1 },
    { "STATIC", "ANUNCIO + MACROS", 0, 0, 152, 200, 300, 16, 3022, 5, 5 },
    { "BUTTON", "Anuncio (texto)", 0, BS_OWNERDRAW, 152, 222, 476, 36, RIXP_BTN_ANNOUNCE, 5, 1 },
    { "BUTTON", "m1", 0, BS_OWNERDRAW, 152, 270, 88, 34, RIXP_BTN_MBASE + 0, 5, 0 },
    { "BUTTON", "m2", 0, BS_OWNERDRAW, 252, 270, 88, 34, RIXP_BTN_MBASE + 1, 5, 0 },
    { "BUTTON", "m3", 0, BS_OWNERDRAW, 352, 270, 88, 34, RIXP_BTN_MBASE + 2, 5, 0 },
    { "BUTTON", "m4", 0, BS_OWNERDRAW, 452, 270, 88, 34, RIXP_BTN_MBASE + 3, 5, 0 },
    { "BUTTON", "m5", 0, BS_OWNERDRAW, 552, 270, 88, 34, RIXP_BTN_MBASE + 4, 5, 0 },
    { "STATIC", "PLANTILLAS  ·  [panel] en RiXGM.ini", 0, 0, 152, 320, 300, 16, 3023, 5, 5 },
    { "STATIC",
      "Aviso/Aviso server/Anuncio usan el campo TEXTO y sus plantillas\n"
      "([panel] aviso=/aviso %s ...). Kick/Ban/Silenciar usan el campo\n"
      "JUGADOR. m1..m5 = [macros]. Recargar ini: COMANDOS > Mantenimiento.",
      0, 0, 152, 342, 476, 52, 3024, 5, 7 },
};

static const char* const kPanelPageNames[5] = {
    "Comandos", "Criaturas", "Sala", "Parches", "Chat y avisos"
};
static int g_iPanelPage = 0;    // nav index 0..4 (active page)
// (g_iLiveGt / g_iLiveKind live with the panel globals ABOVE - the refresh
//  writes them before this table is ever reached)

static const RixpCtrl* RixpFindCtrl(int id)
{
    const int n = (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]));
    for (int i = 0; i < n; ++i)
        if (kPanelCtrls[i].id == id) return &kPanelCtrls[i];
    return NULL;
}

// Switch the nav page: hide every other page's controls, repaint the rail
// (the active item paints differently) and the edit frames. GUI thread.
static void RixpSetPage(int p)
{
    if (p < 0 || p >= 5 || !g_hPanel) return;
    g_iPanelPage = p;
    const int n = (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]));
    for (int i = 0; i < n; ++i) {
        if (kPanelCtrls[i].page <= 0) continue;      // sticky stays visible
        HWND hc = GetDlgItem(g_hPanel, kPanelCtrls[i].id);
        if (!hc) continue;
        ShowWindow(hc, (kPanelCtrls[i].page == p + 1) ? SW_SHOWNA : SW_HIDE);
    }
    InvalidateRect(g_hPanel, NULL, FALSE);
}

// Darken a color for the pressed state.
static COLORREF RixDarken(COLORREF c, int amt)
{
    int r = (int)(c & 0xFF) - amt;
    int g = (int)((c >> 8) & 0xFF) - amt;
    int b = (int)((c >> 16) & 0xFF) - amt;
    if (r < 0) r = 0; if (g < 0) g = 0; if (b < 0) b = 0;
    return RGB((BYTE)r, (BYTE)g, (BYTE)b);
}

// Toggle-caption state: "...: ON"/": OK" -> 1, "...: ERR" -> -1, else 0
// (OFF/off/digits/"?" = neutral). Used by the owner-draw fill color.
static int RixCaptionState(HWND h)
{
    char c[48];
    if (!h || !GetWindowTextA(h, c, sizeof(c))) return 0;
    const char* p = strrchr(c, ':');
    p = p ? p + 1 : c;
    while (*p == ' ') ++p;
    if (strncmp(p, "ON", 2) == 0 || strncmp(p, "OK", 2) == 0) return 1;
    if (strncmp(p, "ERR", 3) == 0) return -1;
    return 0;
}

// The spawn executor shared by Invocar / Invocar x3 / the quick favorites
// (extracted from the old SPAWN case in S97 - same checks, same wording).
static void RixpDoSpawn(int cid, int cnt)
{
    if (!cfg_creaturesOn) {
        RixpStatus("criaturas desactivadas ([creatures] enabled=0)");
        return;
    }
    if (!RixRefreshCreatureApi(true)) {          // S92: live re-check
        RixpStatus("api incompleta: falta %s", RixCreatureApiMissing());
        return;
    }
    if (cid < 0) { RixpStatus("id invalido"); return; }
    if (RixQueueSpawn(RixCreatureSlotFromId(cid), cnt))
        RixpStatus("invocacion en cola: slot %d x%d (se ejecuta en el "
                   "hilo del juego, 1 frame)",
                   RixCreatureSlotFromId(cid), cnt);
    else
        RixpStatus("ya hay una invocacion pendiente (espera 1 frame)");
}
