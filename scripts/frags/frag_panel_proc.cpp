// --- window procedure (S97 v2: painted zones + owner-draw buttons) --------

static LRESULT CALLBACK RixpPanelProc(HWND h, UINT msg, WPARAM wp, LPARAM lp)
{
    switch (msg) {
    case RIXP_WM_TOGGLE:                    // wp: 0 hide, 1 show, 2 toggle
        if (wp == 2) wp = IsWindowVisible(h) ? 0 : 1;
        ShowWindow(h, wp ? SW_SHOWNA : SW_HIDE);
        LogLine("panel: %s", wp ? "visible" : "oculto");
        return 0;
    case WM_TIMER:
        if (wp == 1) {
            if (cfg_panelKey) {
                SHORT s = GetAsyncKeyState((int)cfg_panelKey);
                bool down = (s & 0x8000) != 0;
                if (down && !g_bPanelKeyLatch)
                    SendMessageA(h, RIXP_WM_TOGGLE, 2, 0);
                g_bPanelKeyLatch = down;
            }
            // FASE 5: mirror the latest spawn result into the status line
            // (written by the GAME thread under g_csSpawnResult - this poll
            // is the only cross-thread read, exactly the CS-guarded pattern)
            static LONG nLastRes = 0;
            if (g_lSpawnResultSeq != nLastRes) {
                nLastRes = g_lSpawnResultSeq;
                if (g_bCsSpawnInit) EnterCriticalSection(&g_csSpawnResult);
                char rb[160];
                strncpy(rb, g_szSpawnResult, sizeof(rb) - 1);
                rb[sizeof(rb) - 1] = 0;
                if (g_bCsSpawnInit) LeaveCriticalSection(&g_csSpawnResult);
                if (rb[0] && g_hPanelStatus)
                    SetWindowTextA(g_hPanelStatus, rb);
            }
            static int nTicks = 0;          // ~0.5 s: refresh the ctx line
            if (++nTicks >= 16) { nTicks = 0; RixpRefreshCtx(); RixpRefreshRt(); }
        }
        return 0;
    case WM_CLOSE:                           // X hides; the panel never dies
        ShowWindow(h, SW_HIDE);
        LogLine("panel: oculto (boton X)");
        return 0;
    // -- S97: paint the chrome - header band, rail, status band, dividers,
    //    and the flat 1px frames around the (borderless) edit fields. The
    //    children (buttons/statics/edits) paint themselves on top. --
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(h, &ps);
        if (!dc) return 0;
        RECT r;
        // header band + accent underline
        SetRect(&r, 0, 0, kRixpW, kRixpHdrH);
        FillRect(dc, &r, g_hbrUiDeep);
        SetRect(&r, 0, kRixpHdrH - 2, kRixpW, kRixpHdrH);
        FillRect(dc, &r, g_hbrUiGold);
        // nav rail + rail/content separator + status band + its top line
        SetRect(&r, 0, kRixpHdrH, kRixpRailW, kRixpStatY);
        FillRect(dc, &r, g_hbrUiRail);
        SetRect(&r, kRixpRailW, kRixpHdrH, kRixpRailW + 1, kRixpStatY);
        FillRect(dc, &r, g_hbrUiBrd);
        SetRect(&r, 0, kRixpStatY, kRixpW, kRixpH);
        FillRect(dc, &r, g_hbrUiDeep);
        SetRect(&r, 0, kRixpStatY, kRixpW, kRixpStatY + 1);
        FillRect(dc, &r, g_hbrUiBrd);
        // sticky-bar divider (between the target bar and the page content)
        SetRect(&r, kRixpRailW + 8, 114, kRixpW - 12, 115);
        FillRect(dc, &r, g_hbrUiBrd);
        // header text: RiXGM (gold) + subtitle (muted) + page (right)
        SetBkMode(dc, TRANSPARENT);
        HFONT of = (HFONT)SelectObject(dc, g_fntPanelBig);
        SetTextColor(dc, kUiGold);
        TextOutA(dc, 16, 4, "RiXGM", 5);
        SelectObject(dc, g_fntPanelSmall);
        SetTextColor(dc, kUiMuted);
        char sub[96];
        snprintf(sub, sizeof(sub), "PANEL GM  -  hack solo-GM  -  %s",
                 RIXGM_VERSION);
        sub[sizeof(sub) - 1] = 0;
        TextOutA(dc, 17, 34, sub, lstrlenA(sub));
        SelectObject(dc, g_fntPanelTitle);
        SetTextColor(dc, kUiText);
        const char* pg = kPanelPageNames[g_iPanelPage];
        SetTextAlign(dc, TA_RIGHT);
        TextOutA(dc, kRixpW - 12, 8, pg, lstrlenA(pg));
        SelectObject(dc, g_fntPanelSmall);
        SetTextColor(dc, kUiMuted);
        const char* hint = "INSERT mostrar/ocultar  -  /rix panel";
        TextOutA(dc, kRixpW - 12, 32, hint, lstrlenA(hint));
        SetTextAlign(dc, TA_LEFT);
        SelectObject(dc, of);
        // flat frames around the VISIBLE edit fields (borderless edits get
        // a 1px card border painted by the parent - modern flat inputs)
        const int n = (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]));
        for (int i = 0; i < n; ++i) {
            const RixpCtrl* c = &kPanelCtrls[i];
            if (c->cls[0] != 'E') continue;              // EDIT only
            if (c->page != 0 && c->page != g_iPanelPage + 1) continue;
            SetRect(&r, c->x - 1, c->y - 1, c->x + c->w + 1, c->y + c->h + 1);
            FrameRect(dc, &r, g_hbrUiBrd);
        }
        EndPaint(h, &ps);
        return 0;
    }
    // -- S97: owner-draw buttons (BS_OWNERDRAW): flat rounded rect, kind
    //    color, pressed state, focus dots, live-mode highlight. --
    case WM_DRAWITEM: {
        const DRAWITEMSTRUCT* dis = (const DRAWITEMSTRUCT*)lp;
        if (!dis || dis->CtlType != ODT_BUTTON) break;
        const int id = (int)dis->CtlID;
        const RixpCtrl* c = RixpFindCtrl(id);
        const int kind = c ? c->kind : 0;
        COLORREF fill = kUiCard, txt = kUiText, brd = kUiCardBrd;
        bool big = false;
        int navActive = -1;
        switch (kind) {
        case 1: fill = kUiPrimary; brd = kUiPrimaryHi; txt = kUiText; big = true; break;
        case 2: fill = kUiDanger;  brd = kUiDangerBrd; txt = kUiText;  break;
        case 3: {                                    // toggle: caption-driven
            int st = RixCaptionState(dis->hwndItem);
            if (st > 0)      { fill = kUiOn;  brd = kUiOnBrd;  }
            else if (st < 0) { fill = kUiErr; brd = kUiErrBrd; }
            else             { fill = kUiOff; brd = kUiCardBrd; }
            txt = kUiText;
            break;
        }
        case 4:                                      // nav rail item
            navActive = (id == RIXP_BTN_NAV + g_iPanelPage) ? 1 : 0;
            if (navActive) { fill = kUiCard; brd = kUiCardBrd; txt = kUiText; big = true; }
            else           { fill = kUiRail; brd = kUiRail;    txt = kUiMuted; }
            break;
        default: break;                             // normal button
        }
        // live mode highlight (page SALA): gold ring on the CURRENT kind/gt
        if (kind == 0) {
            if (id >= RIXP_BTN_KIND0 && id <= RIXP_BTN_KIND3 &&
                (id - RIXP_BTN_KIND0) == g_iLiveKind) {
                brd = kUiPrimaryHi; txt = kUiGold;
            }
            static const int kGtIds[6]  = { RIXP_BTN_GT1, RIXP_BTN_GT2,
                RIXP_BTN_GT3, RIXP_BTN_GT4, RIXP_BTN_GT7, RIXP_BTN_GT9 };
            static const int kGtVal[6]  = { 1, 2, 3, 4, 7, 9 };
            for (int i = 0; i < 6; ++i)
                if (id == kGtIds[i] && kGtVal[i] == g_iLiveGt) {
                    brd = kUiPrimaryHi; txt = kUiGold; break;
                }
        }
        if (dis->itemState & ODS_SELECTED) fill = RixDarken(fill, 26);
        RECT rc = dis->rcItem;
        HBRUSH hb = CreateSolidBrush(fill);
        HPEN   hp = CreatePen(PS_SOLID, 1, brd);
        HGDIOBJ ob = SelectObject(dis->hDC, hb);
        HGDIOBJ op = SelectObject(dis->hDC, hp);
        RoundRect(dis->hDC, rc.left, rc.top, rc.right, rc.bottom, 7, 7);
        if (kind == 4 && navActive) {          // the gold bar on the active item
            RECT bar; SetRect(&bar, rc.left + 3, rc.top + 6,
                              rc.left + 6, rc.bottom - 6);
            FillRect(dis->hDC, &bar, g_hbrUiGold);
        }
        char cap[64];
        int ncap = GetWindowTextA(dis->hwndItem, cap, sizeof(cap));
        SetBkMode(dis->hDC, TRANSPARENT);
        SetTextColor(dis->hDC, txt);
        HFONT of2 = (HFONT)SelectObject(dis->hDC,
                                        big ? g_fntPanelTitle : g_fntPanel);
        RECT rt = rc;
        if (kind == 4 && navActive) rt.left += 8;   // clear of the gold bar
        DrawTextA(dis->hDC, cap, ncap, &rt,
                  DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS);
        SelectObject(dis->hDC, of2);
        SelectObject(dis->hDC, op);
        SelectObject(dis->hDC, ob);
        DeleteObject(hb);
        DeleteObject(hp);
        if (dis->itemState & ODS_FOCUS) {
            RECT rf = rc; InflateRect(&rf, -3, -3);
            DrawFocusRect(dis->hDC, &rf);
        }
        return TRUE;
    }
    case WM_CTLCOLORSTATIC: {
        HDC dc = (HDC)wp;
        const int cid = GetDlgCtrlID((HWND)lp);
        // the 4 status lines live on the painted deep band
        if (cid == RIXP_ID_STATUS || cid == RIXP_ID_CTX ||
            cid == RIXP_ID_ROOMSTATE || cid == RIXP_ID_ROOMOPTS) {
            SetBkColor(dc, kUiDeep);
            SetTextColor(dc, (cid == RIXP_ID_STATUS) ? kUiText : kUiInfo);
            return (LRESULT)g_hbrUiDeep;
        }
        const RixpCtrl* c = RixpFindCtrl(cid);
        const int kind = c ? c->kind : 7;
        SetBkColor(dc, kPanelClrBg);
        SetTextColor(dc, (kind == 5) ? kUiGold : (kind == 6) ? kUiMuted
                                                             : kUiInfo);
        return (LRESULT)g_hbrPanelBg;
    }
    case WM_CTLCOLOREDIT:
        SetBkColor((HDC)wp, kPanelClrEditBg);
        SetTextColor((HDC)wp, kPanelClrText);
        return (LRESULT)g_hbrPanelEditBg;
    case WM_COMMAND:
        if (HIWORD(wp) == BN_CLICKED) RixpOnButton((int)LOWORD(wp));
        return 0;
    }
    return DefWindowProcA(h, msg, wp, lp);
}
