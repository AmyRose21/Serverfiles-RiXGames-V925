/* S107 - config from RixErrorPop.ini via kernel32 profile APIs */
#include "common.h"

RixConfig g_cfg;

static int IniInt(const char* section, const char* key, int def)
{
    char path[MAX_PATH];
    GetIniPath(path, sizeof(path));
    return GetPrivateProfileIntA(section, key, def, path);
}

void Cfg_Load(void)
{
    g_cfg.show_fatal        = IniInt("popup", "show_fatal", 1);
    g_cfg.show_native       = IniInt("popup", "show_native", 1);
    g_cfg.show_warnings     = IniInt("popup", "show_warnings", 0);
    g_cfg.show_infos        = IniInt("popup", "show_infos", 0);
    g_cfg.max_per_site      = IniInt("popup", "max_per_site", 5);
    g_cfg.copy_clipboard    = IniInt("popup", "copy_clipboard", 1);
    g_cfg.popup_heap_fatal  = IniInt("popup", "popup_heap_fatal", 1);   /* S109 */
    g_cfg.popup_wait_secs   = IniInt("popup", "popup_wait_secs", 120);  /* S109 */
    g_cfg.log_enable        = IniInt("log", "enable", 1);
    g_cfg.log_first_chance  = IniInt("log", "log_first_chance", 1);
    g_cfg.rotate_kb         = IniInt("log", "rotate_kb", 4096);
    g_cfg.hook_engine_exports = IniInt("hooks", "hook_engine_exports", 1);
    g_cfg.hook_messagebox   = IniInt("hooks", "hook_messagebox", 1);
    g_cfg.dialog_popup      = IniInt("hooks", "dialog_popup", 1);
    g_cfg.block_filter_replace = IniInt("hooks", "block_filter_replace", 1);
    g_cfg.reassert_secs     = IniInt("hooks", "reassert_secs", 5);
    g_cfg.monitor_secs      = IniInt("hooks", "monitor_secs", 7200);
    g_cfg.show_startup      = IniInt("popup", "show_startup", 1);
    g_cfg.show_silent_exit  = IniInt("popup", "show_silent_exit", 1);
    g_cfg.status_vk         = IniInt("status", "status_vk", 123);
    g_cfg.write_dump        = IniInt("dump", "write_dump", 1);
    g_cfg.verbose           = IniInt("debug", "verbose", 0);
}
