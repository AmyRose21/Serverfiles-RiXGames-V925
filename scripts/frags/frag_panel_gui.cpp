// --- the GUI thread (S97 v2: 660x600, 5 pages, flat dark theme) -------------

static DWORD WINAPI RixpGuiThread(LPVOID)
{
    // the theme: dark blue-gray surfaces + a gold accent (Rakion-ish)
    g_hbrPanelBg     = CreateSolidBrush(kPanelClrBg);
    g_hbrPanelEditBg = CreateSolidBrush(kPanelClrEditBg);
    g_hbrUiDeep      = CreateSolidBrush(kUiDeep);
    g_hbrUiRail      = CreateSolidBrush(kUiRail);
    g_hbrUiGold      = CreateSolidBrush(kUiPrimaryHi);
    g_hbrUiBrd       = CreateSolidBrush(kUiCardBrd);
    // fonts: Segoe UI on modern Windows, mapper-fallback elsewhere
    g_fntPanel      = CreateFontA(-14, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelTitle = CreateFontA(-16, 0, 0, 0, FW_BOLD, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelBig   = CreateFontA(-24, 0, 0, 0, FW_BOLD, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelSmall = CreateFontA(-12, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelSect  = CreateFontA(-12, 0, 0, 0, FW_BOLD, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    if (!g_fntPanel)      g_fntPanel      = (HFONT)GetStockObject(DEFAULT_GUI_FONT);
    if (!g_fntPanelTitle) g_fntPanelTitle = g_fntPanel;
    if (!g_fntPanelBig)   g_fntPanelBig   = g_fntPanelTitle;
    if (!g_fntPanelSmall) g_fntPanelSmall = g_fntPanel;
    if (!g_fntPanelSect)  g_fntPanelSect  = g_fntPanelTitle;

    WNDCLASSA wc;
    memset(&wc, 0, sizeof(wc));
    wc.style         = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc   = RixpPanelProc;
    wc.hInstance     = (HINSTANCE)&__ImageBase;
    wc.hCursor       = LoadCursorA(NULL, (LPCSTR)IDC_ARROW);
    wc.hbrBackground = g_hbrPanelBg;
    wc.lpszClassName = "RiXGMPanelClass";
    if (!RegisterClassA(&wc)) {
        LogLine("panel: RegisterClassA FAIL (GUI no arranca, todo lo demas sigue)");
        return 0;
    }

    RECT rc; SetRect(&rc, 0, 0, kRixpW, kRixpH);
    AdjustWindowRect(&rc, WS_CAPTION | WS_SYSMENU, FALSE);
    int w = rc.right - rc.left;
    int hgt = rc.bottom - rc.top;
    int sw = GetSystemMetrics(SM_CXSCREEN);
    g_hPanel = CreateWindowExA(WS_EX_TOPMOST | WS_EX_TOOLWINDOW,
        "RiXGMPanelClass", "RiXGM Panel GM  " RIXGM_VERSION,
        WS_POPUP | WS_CAPTION | WS_SYSMENU,
        sw - w - 24, 56, w, hgt, NULL, NULL, (HINSTANCE)&__ImageBase, NULL);
    if (!g_hPanel) {
        LogLine("panel: CreateWindowExA FAIL gle=%u (GUI no arranca)",
                (unsigned)GetLastError());
        return 0;
    }

    for (unsigned i = 0; i < sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]); ++i) {
        const RixpCtrl* c = &kPanelCtrls[i];
        HWND hc = CreateWindowExA(c->ex, c->cls, c->text,
            c->style | WS_CHILD | WS_VISIBLE,
            c->x, c->y, c->w, c->h, g_hPanel, (HMENU)(size_t)c->id,
            (HINSTANCE)&__ImageBase, NULL);
        if (!hc) continue;
        // font by kind: sections bold-small, labels/notes small, rest normal
        HFONT f = g_fntPanel;
        if (c->kind == 5) f = g_fntPanelSect;
        else if (c->kind == 6 || c->kind == 7) f = g_fntPanelSmall;
        SendMessageA(hc, WM_SETFONT, (WPARAM)f, TRUE);
        // pages start hidden except the active one (COMANDOS) + page 0
        if (c->page > 0 && c->page != g_iPanelPage + 1)
            ShowWindow(hc, SW_HIDE);
        if (c->id == RIXP_ID_STATUS)     g_hPanelStatus    = hc;
        if (c->id == RIXP_ID_CTX)        g_hPanelCtx       = hc;
        if (c->id == RIXP_ID_ROOMSTATE)  g_hPanelRoomState = hc;
    }

    // quick-favorite captions + the [creatures] info line (live ini values)
    for (int i = 0; i < 4; ++i) {
        char cap[48];
        snprintf(cap, sizeof(cap), "%s  -  %d", cfg_favName[i], cfg_favId[i]);
        cap[sizeof(cap) - 1] = 0;
        SetDlgItemTextA(g_hPanel, RIXP_BTN_FAV + i, cap);
    }
    {
        char info[96];
        snprintf(info, sizeof(info),
                 "default=%d  -  cuenta=%d  -  tope=%d  -  tecla F10 "
                 "([creatures] RiXGM.ini)",
                 cfg_creatureSlot, cfg_creatureCount, cfg_creatureMax);
        info[sizeof(info) - 1] = 0;
        SetDlgItemTextA(g_hPanel, 3019, info);
    }
    RixpSetPage(0);                 // normalize visibility + first paint

    SetTimer(g_hPanel, 1, 30, NULL);
    RixpRefreshCtx();
    if (cfg_panelShow) {
        ShowWindow(g_hPanel, SW_SHOWNA);
        LogLine("panel: visible (show_on_start=1)");
    }
    LogLine("panel v2 listo: %dx%d, %d controles, 5 paginas, toggle VK%d",
            kRixpW, kRixpH,
            (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0])),
            (int)cfg_panelKey);

    MSG msg;
    while (GetMessageA(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageA(&msg);
    }
    if (g_hPanel) KillTimer(g_hPanel, 1);
    if (g_hPanel) DestroyWindow(g_hPanel);
    g_hPanel = NULL; g_hPanelStatus = NULL; g_hPanelCtx = NULL;
    LogLine("panel: hilo GUI terminado");
    return 0;
}
