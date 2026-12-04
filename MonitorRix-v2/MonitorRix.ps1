# ============================================================
#  MonitorRix.ps1  -  Kit de monitoreo y diagnostico de rix.exe
#  v4 (S41b): struct Toolhelp32 completo (szExePath) + MD5 del disco
#  + Engine.dll vigilada + tabla v21. Companero: MONITOR_RIX.bat
#
#  QUE HACE:
#    - Instala captura automatica de dumps (WER LocalDumps) para rix.exe
#    - Vigila el proceso: al iniciar vuelca los MODULOS cargados con MD5
#      (para confirmar que entitiesmp.dll v5 es el que esta en juego)
#    - Caza los dialogos emergentes del juego (si aparece "Exception!!"
#      captura el TEXTO COMPLETO del dialogo antes de que el proceso muera)
#    - Al morir el proceso: arma INFORME_*.txt con el por que:
#        * Event Log (modulo culpable, codigo de excepcion, offset)
#        * Reportes WER (Report.wer) copiados y parseados
#        * Dump .dmp movido a la carpeta del incidente
#        * Analisis del dump con cdb (si esta instalado): stack completo
#    - Opcional: traza ProcMon (movimientos de archivos/registro/red)
#    - Opcional: traza cdb de TODAS las excepciones en vivo (windbg)
#
#  Requiere: Windows 7+ / PowerShell 5.1 / Administrador (para LocalDumps)
#  No modifica el juego ni el cliente: solo OBSERVA.
# ============================================================

$ErrorActionPreference = 'Continue'
$root     = $PSScriptRoot
$dumpsDir = Join-Path $root 'dumps'
$outDir   = Join-Path $root 'informes'
$werKey   = 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps'
$rixKey   = Join-Path $werKey 'rix.exe'

foreach ($d in @($dumpsDir, $outDir)) {
    if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
}

# ------------------------------------------------------------
#  Utilidades basicas
# ------------------------------------------------------------
function Get-Ts { Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff' }

$generalLog = Join-Path $root 'MonitorRix.log'
function Log {
    param([string]$msg)
    $line = "$(Get-Ts)  $msg"
    Write-Host $line
    try { Add-Content -Path $generalLog -Value $line -Encoding UTF8 } catch { }
}

function Found {
    param([string]$name)
    $cand = @()
    try { $cand += (Get-Command $name -ErrorAction SilentlyContinue).Source } catch { }
    $paths = @(
        (Join-Path $root $name),
        "C:\Sysinternals\$name",
        "C:\Tools\Sysinternals\$name",
        "C:\Sysinternals\ProcMon\$name",
        "${env:ProgramFiles}\Sysinternals\$name",
        "${env:ProgramFiles(x86)}\Sysinternals\$name",
        "${env:ProgramFiles(x86)}\Windows Kits\10\Debuggers\x86\$name",
        "${env:ProgramFiles}\Windows Kits\10\Debuggers\x86\$name",
        "${env:ProgramFiles(x86)}\Windows Kits\10\Debuggers\x64\$name",
        "${env:ProgramFiles}\Windows Kits\10\Debuggers\x64\$name"
    )
    foreach ($p in $paths) { if ($p -and (Test-Path $p)) { $cand += $p } }
    $cand | Select-Object -Unique | Select-Object -First 1
}

# ------------------------------------------------------------
#  P/Invoke: ventanas y dialogos del juego
# ------------------------------------------------------------
Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class Win32Mon {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowTextW(IntPtr h, StringBuilder sb, int max);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassNameW(IntPtr h, StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
}
"@

$script:seenDialogs   = New-Object 'System.Collections.Generic.HashSet[string]'
$script:dialogLogFile = $null

function Get-WinText {
    param([IntPtr]$h)
    $sb = New-Object System.Text.StringBuilder 512
    [void][Win32Mon]::GetWindowTextW($h, $sb, $sb.Capacity)
    $sb.ToString()
}

function Get-WinClass {
    param([IntPtr]$h)
    $sb = New-Object System.Text.StringBuilder 256
    [void][Win32Mon]::GetClassNameW($h, $sb, $sb.Capacity)
    $sb.ToString()
}

function Capture-DialogText {
    param([IntPtr]$hDlg)
    $texts = New-Object System.Collections.Generic.List[string]
    $cb = [Win32Mon+EnumProc] {
        param([IntPtr]$child, [IntPtr]$l)
        $t = Get-WinText $child
        if (-not [string]::IsNullOrWhiteSpace($t)) { $texts.Add($t) }
        return $true
    }
    [void][Win32Mon]::EnumChildWindows($hDlg, $cb, [IntPtr]::Zero)
    return ($texts -join "`n")
}

# Rastrea la ventana en foco: si aparece un dialogo nuevo (#32770) captura
# su contenido completo (el "Exception!!" del engine vive en un dialogo).
function Watch-Foreground {
    $fg = [Win32Mon]::GetForegroundWindow()
    if ($fg -eq [IntPtr]::Zero) { return }
    $cls = Get-WinClass $fg
    if ($cls -ne '#32770') { return }
    $key = $fg.ToInt64().ToString()
    if (-not $script:seenDialogs.Add($key)) { return }
    $title = Get-WinText $fg
    $body  = Capture-DialogText $fg
    $entry = @"

===== DIALOGO CAPTURADO $(Get-Ts) =====
Titulo : $title
Contenido:
$body
======================================
"@
    Write-Host $entry -ForegroundColor Yellow
    if ($script:dialogLogFile) {
        Add-Content -Path $script:dialogLogFile -Value $entry -Encoding UTF8
    }
}

# ------------------------------------------------------------
#  Volcado de modulos del proceso vivo (con MD5)
#  v2 (S40): rix.exe tarda VARIOS SEGUNDOS en cargar las DLL del juego
#  (EntitiesMP.dll, engine.dll...). El primer snapshot se tomaba cuando
#  el proceso acababa de nacer (solo rix.exe + wow64) y soltaba el aviso
#  falso "entitiesmp.dll no aparece". Ahora reintentamos hasta 90 s.
#  v3 (S41): Limitacion REAL de WoW64: PowerShell 64-bit ejecuta
#  rix.exe (32-bit) y .NET Process.Modules del padre NO VE los modulos
#  del hijo de 32-bit (solo rix.exe + wow64*.dll). Por eso el CSV sale
#  con 6 filas aunque el juego tenga las DLL cargadas. Solucion:
#  enumerar los modulos con Toolhelp32 (CreateToolhelp32Snapshot con
#  TH32CS_SNAPMODULE|MODULE32, que SI ve los modulos WoW64 del proceso).
# ------------------------------------------------------------
if (-not ([System.Management.Automation.PSTypeName]'ModEnum').Type) {
Add-Type -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class ModEnum {
    [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
    static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint pid);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool Module32FirstW(IntPtr snap, ref MODULEENTRY32W me);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool Module32NextW(IntPtr snap, ref MODULEENTRY32W me);
    [DllImport("kernel32.dll")]
    static extern bool CloseHandle(IntPtr h);
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    public struct MODULEENTRY32W {
        public uint dwSize;
        public uint th32ModuleID;
        public uint th32ProcessID;
        public uint GlblcntUsage;
        public uint ProccntUsage;
        public IntPtr modBaseAddr;
        public uint modBaseSize;
        public IntPtr hModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=256)]
        public string szModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)]
        public string szExePath;
    }
    public static List<string[]> List(uint pid) {
        var outl = new List<string[]>();
        const uint SNAP = 0x00000008 | 0x00000010;  // MODULE | MODULE32
        IntPtr snap = CreateToolhelp32Snapshot(SNAP, pid);
        if (snap == IntPtr.Zero || snap == (IntPtr)(-1)) return outl;  // error en GetLastError()
        var me = new MODULEENTRY32W(); me.dwSize = (uint)Marshal.SizeOf(typeof(MODULEENTRY32W));
        if (Module32FirstW(snap, ref me)) {
            do {
                outl.Add(new string[] {
                    me.szExePath,
                    me.modBaseAddr.ToString("X"),
                    me.th32ProcessID.ToString(),
                    me.modBaseSize.ToString()
                });
            } while (Module32NextW(snap, ref me));
        }
        CloseHandle(snap);
        return outl;
    }
}
"@
} # fin del guard Add-Type (ModEnum)

function Get-ModuleRows {
    param([System.Diagnostics.Process]$proc)
    $rows = @()
    try {
        # 1) Toolhelp32: SI ve los modulos 32-bit dentro del proceso WoW64
        #    (struct completo v4: dwSize correcto; v3 fallaba silencioso)
        $mods = [ModEnum]::List([uint32]$proc.Id)
        if ($mods.Count -gt 0) {
            foreach ($m in $mods) {
                $name = [System.IO.Path]::GetFileName($m[0])
                $md5 = ''
                try {
                    if ($m[0] -and (Test-Path -LiteralPath $m[0])) {
                        $md5 = (Get-FileHash -LiteralPath $m[0] -Algorithm MD5 -ErrorAction Stop).Hash
                    }
                } catch { $md5 = '(sin acceso)' }
                $ver = ''
                try { $ver = ([System.Diagnostics.FileVersionInfo]::GetVersionInfo($m[0])).FileVersion } catch { }
                $rows += [pscustomobject]@{
                    Modulo    = $name
                    Ruta      = $m[0]
                    Version   = $ver
                    Base      = ('0x{0}' -f $m[1])
                    MD5       = $md5
                }
            }
            return $rows
        }
        # 2) fallback: .NET (solo modulo 64-bit del padre; parcial)
        foreach ($m in $proc.Modules) {
            $md5 = ''
            try {
                if ($m.FileName -and (Test-Path $m.FileName)) {
                    $md5 = (Get-FileHash -Path $m.FileName -Algorithm MD5 -ErrorAction Stop).Hash
                }
            } catch { $md5 = '(sin acceso)' }
            $rows += [pscustomobject]@{
                Modulo    = $m.ModuleName
                Ruta      = $m.FileName
                Version   = $m.FileVersion
                Base      = ('0x{0:X}' -f $m.BaseAddress.ToInt64())
                MD5       = $md5
            }
        }
    } catch { return $null }

    # 3) red de seguridad v4: DLL criticas DIRECTO DEL DISCO (Bin\).
    #    Aunque la enumeracion en vivo falle, el MD5 queda en el CSV:
    #    con eso atribuimos el crash a la version que toca.
    if ($proc -and $proc.Path) {
        $bin = Split-Path -Parent $proc.Path
        $criticas = @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll',
                      'UIToolKit.dll','KeyHook.dll','Buddy2.dll','libtcmalloc_minimal.dll')
        foreach ($dll in $criticas) {
            $p = Join-Path $bin $dll
            if (Test-Path -LiteralPath $p) {
                $md5 = ''
                try { $md5 = (Get-FileHash -LiteralPath $p -Algorithm MD5 -ErrorAction Stop).Hash } catch { $md5 = '(sin acceso)' }
                $ver = ''
                try { $ver = ([System.Diagnostics.FileVersionInfo]::GetVersionInfo($p)).FileVersion } catch { }
                if (-not ($rows | Where-Object { $_.Modulo -ieq $dll })) {
                    $rows += [pscustomobject]@{
                        Modulo    = $dll
                        Ruta      = $p
                        Version   = $ver
                        Base      = '(en disco)'
                        MD5       = $md5
                    }
                }
            }
        }
    }
    return $rows
}

function Save-ModuleSnapshot {
    param([System.Diagnostics.Process]$proc, [string]$destCsv)
    # refrescar el proceso para ver los modulos recien cargados
    $proc.Refresh()
    $rows = Get-ModuleRows -proc $proc
    if (-not $rows) {
        Log "AVISO: no pude enumerar modulos (acceso denegado?)"
        return
    }
    $deadline = (Get-Date).AddSeconds(90)
    $seenFirst = $false
    # v4: la fila del DISCO (Base '(en disco)') llega al instante; esperamos
    # la enumeracion VIVA (Base real de ASLR, util para leer el dump):
    while ($true) {
        $vivo = $rows | Where-Object { $_.Modulo -like '*entitiesmp*' -and $_.Base -ne '(en disco)' }
        if ($vivo) { break }
        if ((Get-Date) -gt $deadline) { break }
        if (-not $seenFirst) {
            Log "Esperando a que el juego cargue EntitiesMP.dll (reintentando hasta 90 s)..."
            $seenFirst = $true
        }
        Start-Sleep -Seconds 3
        try {
            $proc.Refresh()
            $fresh = Get-ModuleRows -proc $proc
            if ($fresh) { $rows = $fresh }
        } catch { }
        if ($proc.HasExited) { break }
    }
    $rows | Export-Csv -Path $destCsv -NoTypeInformation -Encoding UTF8
    Log "Modulos cargados: $($rows.Count) (detalle en $destCsv)"
    $ent = $rows | Where-Object { $_.Modulo -like '*entitiesmp*' }
    foreach ($e in $ent) {
        Log ("DLL EN JUEGO: {0}  MD5 {1}  Base {2}" -f $e.Ruta, $e.MD5, $e.Base)
    }
    if (-not $ent) {
        Log "AVISO: entitiesmp.dll sigue sin aparecer tras 90 s de reintentos."
        Log "        (Si el juego murio antes de cargarla es normal; si no, manda el CSV.)"
    }
    # Las versiones conocidas (parche RiX + donantes):
    $mapa = @{
        'D44561F8BE255ACEB211D0AC7E0D6CBD' = 'v21 (S41b: encodings fcomip/fsubrp) <-- ACTUAL'
        '43DC18F32B405A2D46F654C37F4DEF71' = 'v20 (S41) - CRASHA: #UD 0xC000001D @ 0x9a99fa'
        '13F116E5EA00C458591AACBE4DF78C9B' = 'v19 (S40: box per-eje + capacity)'
        '7D595D5871A1371B8A94DBA8BA4B280F' = 'v18 (S39: guard spawn-zone)'
        'CAC0B11DE9986A3EE7CC295C9FE08401' = 'v19-beta (capacity sin box fix)'
        '9D29238984A36D5D62888AAE39F4046C' = 'v4 (S23, id 1216)'
        '9B20BC25A930F6F6542E401AB4C4B446' = 'v5 (S25, donante)'
        'CD967EC6E02E5C962D765A75D2705101' = 'v3 (S22, id 32011)'
    }
    foreach ($e in $ent) {
        $k = ($e.MD5 -replace '-', '')
        if ($mapa.ContainsKey($k)) { Log ("-> esa entitiesmp.dll es la {0}" -f $mapa[$k]) }
        else { Log "-> MD5 de entitiesmp.dll NO esta en la tabla: $k (mandalo para identificarla)" }
    }
    # Vigilancia v4 de Engine.dll y GameMP.dll (motor nativo):
    $eng = $rows | Where-Object { $_.Modulo -ieq 'Engine.dll' }
    if ($eng) {
        Log ("DLL EN JUEGO: {0}  MD5 {1}  Base {2} (motor nativo)" -f $eng.Ruta, $eng.MD5, $eng.Base)
    } else {
        Log 'AVISO: Engine.dll no aparece en la enumeracion (revisala en el CSV).'
    }
}

# ------------------------------------------------------------
#  Event Log / WER
# ------------------------------------------------------------
function Get-RixCrashEvents {
    param([int]$SecondsBack = 180)
    $since = (Get-Date).AddSeconds(-$SecondsBack)
    $ev = @()
    try {
        $ev = Get-WinEvent -FilterHashtable @{ LogName = 'Application'; StartTime = $since } `
             -ErrorAction SilentlyContinue |
             Where-Object { $_.Message -match 'rix\.exe' }
    } catch { }
    $ev
}

function Parse-WerFile {
    param([string]$path)
    $kv = @{}
    foreach ($line in (Get-Content -Path $path -ErrorAction SilentlyContinue)) {
        if ($line -match '^(?<k>[^=\r\n]+)=(?<v>.*)$') { $kv[$Matches['k']] = $Matches['v'] }
    }
    $kv
}

function Copy-RecentWerReports {
    param([string]$dest, [int]$MinutesBack = 10)
    $bases = @(
        (Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\WER\ReportArchive'),
        (Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\WER\ReportQueue'),
        (Join-Path $env:ProgramData 'Microsoft\Windows\WER\ReportArchive'),
        (Join-Path $env:ProgramData 'Microsoft\Windows\WER\ReportQueue')
    )
    $copiados = @()
    $cutoff = (Get-Date).AddMinutes(-$MinutesBack)
    foreach ($b in $bases) {
        if (-not (Test-Path $b)) { continue }
        Get-ChildItem -Path $b -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match 'rix' -and $_.LastWriteTime -gt $cutoff } |
        ForEach-Object {
            $target = Join-Path $dest ('WER_' + $_.Name)
            try {
                Copy-Item -Path $_.FullName -Destination $target -Recurse -Force -ErrorAction Stop
                $copiados += $target
            } catch { }
        }
    }
    $copiados
}

# ------------------------------------------------------------
#  LocalDumps: instalar / desinstalar
# ------------------------------------------------------------
function Install-LocalDumps {
    Log "Instalando captura de dumps (WER LocalDumps) para rix.exe..."
    if (-not (Test-Path $rixKey)) {
        New-Item -Path $rixKey -Force | Out-Null
    }
    New-ItemProperty -Path $rixKey -Name 'DumpFolder' -Value $dumpsDir -PropertyType ExpandString -Force | Out-Null
    New-ItemProperty -Path $rixKey -Name 'DumpType'   -Value 2 -PropertyType DWord -Force | Out-Null
    New-ItemProperty -Path $rixKey -Name 'DumpCount'  -Value 10 -PropertyType DWord -Force | Out-Null
    $werSvc = Get-Service -Name WerSvc -ErrorAction SilentlyContinue
    if ($werSvc -and $werSvc.Status -ne 'Running') {
        Log "AVISO: el servicio WerSvc no esta corriendo; los dumps podrian no generarse."
        Log "        Prueba: net start WerSvc  (o ponlo en Automatico en services.msc)"
    }
    Log "LocalDumps OK -> los proximos cierres de rix.exe dejaran dumps en:"
    Log "   $dumpsDir"
}

function Uninstall-LocalDumps {
    if (Test-Path $rixKey) {
        Remove-Item -Path $rixKey -Recurse -Force
        Log "LocalDumps de rix.exe desinstalado."
    } else {
        Log "No habia LocalDumps de rix.exe instalado."
    }
}

# ------------------------------------------------------------
#  Traduccion de codigos de excepcion
# ------------------------------------------------------------
function Explain-ExceptionCode {
    param([string]$code)
    $mapa = @{
        'C0000005' = '0xC0000005 = ACCESO VIOLADO (lectura/escritura de memoria invalida). El tipico crash de puntero: alguien leyo memoria que no es suya.'
        'C0000094' = '0xC0000094 = DIVISION POR CERO'
        'C00000FD' = '0xC00000FD = STACK OVERFLOW (recursion infinita / stack corrompido)'
        'C0000409' = '0xC0000409 = FAST FAIL (corrupcion de stack o guardia del compilador)'
        '80000003' = '0x80000003 = BREAKPOINT (int3) - a veces un assert del engine'
        'C0000374' = '0xC0000374 = HEAP CORRUPTED (la memoria del heap quedo rota)'
        'E06D7363' = '0xE06D7363 = excepcion de C++ (throw) - el engine capturo un error C++'
    }
    $k = ($code -replace '0x', '').ToUpper()
    if ($mapa.ContainsKey($k)) { $mapa[$k] } else { "Codigo de excepcion: $code" }
}

# ------------------------------------------------------------
#  Post-mortem: se ejecuta cuando rix.exe muere
# ------------------------------------------------------------
function Invoke-PostMortem {
    param([datetime]$startedAt, [datetime]$diedAt, [hashtable]$extra = @{})

    $stamp   = Get-Date -Format 'yyyyMMdd_HHmmss'
    $caseDir = Join-Path $outDir ("INFORME_$stamp")
    New-Item -ItemType Directory -Path $caseDir -Force | Out-Null
    $informe = Join-Path $caseDir 'INFORME.txt'
    $script:dialogLogFile = Join-Path $caseDir 'dialogos-capturados.txt'

    Log ""
    Log "======================================================"
    Log " rix.exe SE CERRO - recopilando la autopsia..."
    Log " Carpeta del incidente: $caseDir"
    Log "======================================================"

    # 1) Eventos del log de aplicacion
    $events = Get-RixCrashEvents -SecondsBack 300
    $eventosTxt = Join-Path $caseDir 'eventos-aplicacion.txt'
    if ($events) {
        $events | ForEach-Object {
            "----- Evento $($_.Id) [$($_.ProviderName)] $($_.TimeCreated) -----" +
            "`r`n$($_.Message)"
        } | Out-File -FilePath $eventosTxt -Encoding UTF8
        Log "Eventos de rix.exe encontrados: $($events.Count) (eventos-aplicacion.txt)"
    } else {
        Log "Sin eventos de rix.exe en el log de aplicacion (cierre limpio o WER desactivado)."
    }

    # 2) Reportes WER copiados y parseados
    $werCopied = Copy-RecentWerReports -dest $caseDir -MinutesBack 10
    if ($werCopied) {
        Log "Reportes WER copiados: $($werCopied.Count)"
    }
    $werTxt = Join-Path $caseDir 'reporte-wer.txt'
    $modCulpa = ''; $excCode = ''; $faultOff = ''
    foreach ($rep in $werCopied) {
        $werIni = Join-Path $rep 'Report.wer'
        if (-not (Test-Path $werIni)) { continue }
        $kv = Parse-WerFile -path $werIni
        $lines = Get-Content -Path $werIni | Where-Object { $_ -match '^(Sig|DynamicSig|EventTime|AppName|AppPath)' }
        $lines | Out-File -FilePath $werTxt -Append -Encoding UTF8
        foreach ($k in $kv.Keys) {
            if ($k -match 'Sig\[\d\]\.Name=Module') { }
            if ($k -match 'Sig\[4\]') { $modCulpa = $kv[$k] }
            if ($k -match 'Sig\[6\]') { $excCode = $kv[$k] }
            if ($k -match 'Sig\[7\]') { $faultOff = $kv[$k] }
        }
    }

    # 3) Dump generado por LocalDumps
    $dmp = $null
    if (Test-Path $dumpsDir) {
        $dmp = Get-ChildItem -Path $dumpsDir -Filter '*.dmp' -ErrorAction SilentlyContinue |
               Sort-Object LastWriteTime -Descending | Select-Object -First 1
    }
    $analisisTxt = $null
    if ($dmp -and $dmp.LastWriteTime -gt (Get-Date).AddMinutes(-10)) {
        $dmpDest = Join-Path $caseDir $dmp.Name
        Copy-Item -Path $dmp.FullName -Destination $dmpDest -Force
        Log "Dump encontrado: $($dmp.Name) ($( [math]::Round($dmp.Length/1MB,1) ) MB) - copiado al incidente."

        # 4) Analisis del dump con cdb si existe
        $cdb = Found 'cdb.exe'
        if ($cdb) {
            Log "Analizando el dump con cdb (esto tarda un poco)..."
            $analisisTxt = Join-Path $caseDir 'analisis-dump.txt'
            & $cdb -z $dmpDest -c '!analyze -v; lmvm entitiesmp; lmvm Engine; q' 2>&1 |
                Out-File -FilePath $analisisTxt -Encoding UTF8
            Log "Analisis del dump guardado (analisis-dump.txt)."
        } else {
            Log "cdb/windbg no encontrado: el dump queda guardado para analisis posterior."
        }
    }

    # 5) ProcMon: detener y exportar CSV si estaba activo
    if ($extra.ContainsKey('ProcMonExe') -and $extra['ProcMonExe']) {
        $pm = $extra['ProcMonExe']
        Log "Deteniendo ProcMon y convirtiendo la traza a CSV..."
        try {
            & $pm /AcceptEula /Terminate 2>$null
            Start-Sleep -Seconds 2
            $pml = $extra['PmlFile']
            if (Test-Path $pml) {
                $csvT = Join-Path $caseDir 'traza-procmon.csv'
                & $pm /AcceptEula /OpenLog $pml /SaveAs $csvT 2>$null
                Log "Traza ProcMon convertida: $csvT"
            }
        } catch { Log "AVISO: no pude detener/convertir ProcMon: $_" }
    }

    # 6) Armar el INFORME
    $vivo = ($diedAt - $startedAt).TotalSeconds
    $lines = @()
    $lines += "=============================================================="
    $lines += " INFORME DE CIERRE DE rix.exe   ($stamp)"
    $lines += "=============================================================="
    $lines += "Sesion vigilada desde : $startedAt"
    $lines += "El proceso murio a las : $diedAt  (vivo $( [math]::Round($vivo,1) ) segundos)"
    $lines += ""
    if ($events -or $werCopied -or $dmp) {
        $lines += "VEREDICTO: CIERRE POR CRASH (hubo error reportado)."
    } else {
        $lines += "VEREDICTO: cierre SIN error reportado (probablemente cierre normal"
        $lines += "o el propio engine cerro la conexion antes de morir)."
    }
    $lines += ""
    # MD5 de las DLL criticas al morir (atribucion de version):
    $lines += "DLL en juego al morir (MD5 del Bin):"
    if ($script:dllMd5Snapshot) {
        foreach ($k in @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll')) {
            $v = $script:dllMd5Snapshot[$k]
            if ($v) { $lines += "  $k : $v" }
        }
    } else {
        $lines += "  (no capturado: el proceso no arranco bajo vigilancia)"
    }
    $lines += ""
    if ($modCulpa) {
        $lines += "Modulo culpable (WER): $modCulpa"
        $lines += "Codigo de excepcion : $excCode"
        $lines += "Offset dentro del modulo: $faultOff"
        $lines += (Explain-ExceptionCode $excCode)
        if ($modCulpa -match 'entitiesmp') {
            $lines += ""
            $lines += ">>> El crash esta DENTRO de entitiesmp.dll (NUESTRO parche)."
            $lines += ">>> RVA aproximado del fallo = $faultOff (offset desde la base del modulo)."
            $offN = 0
            try { $offN = [Convert]::ToInt64(($faultOff -replace '^0x',''), 16) } catch { }
            if ($offN -ge 0x9a9800 -and $offN -lt 0x9a9b40) {
                $lines += ">>> ESE RVA CAE EN NUESTRO STUB (.exp2 0x9a9800-0x9a9b40):"
                $lines += ">>>   0x9a9800 = hitbox aerea v13 | 0x9a9900 = bucle de dano v14-v21"
            }
            if ($excCode -match 'c000001d') {
                $lines += ">>> 0xC000001D = INSTRUCCION ILEGAL: encoding x87 invalido en el stub"
                $lines += ">>> (v20 tenia fcomip mal codificado en 0x9a99fa; v21 lo corrige)."
            }
        } elseif ($modCulpa -match 'engine') {
            $lines += ""
            $lines += ">>> El crash esta DENTRO de Engine.dll (motor nativo, no lo tocamos)."
            $lines += ">>> Suele significar que el engine recibio datos/estado invalido"
            $lines += ">>> desde una clase del DLL (posible campo del registro todavia incorrecto)."
        }
    }
    foreach ($e in $events) {
        if ($e.Id -eq 1000 -or $e.Id -eq 1001) {
            $lines += ""
            $lines += "----- Evento $($e.Id) a las $($e.TimeCreated) -----"
            $lines += $e.Message
        }
    }
    if ($dmp) { $lines += ""; $lines += "Dump completo: $($dmp.Name) en esta carpeta." }
    if ($analisisTxt) { $lines += "Analisis del dump: analisis-dump.txt (stack completo)." }
    $lines += ""
    $lines += "PROXIMOS PASOS:"
    $lines += " 1. Si dialogos-capturados.txt tiene texto, ESO es la razon del cierre."
    $lines += " 2. Envia este INFORME.txt (+ dialogos-capturados.txt) para analizarlo."
    $lines += " 3. Si hay analisis-dump.txt, envialo entero: trae el stack del crash."
    $lines += "=============================================================="
    $lines | Out-File -FilePath $informe -Encoding UTF8
    Log "INFORME listo: $informe"

    # Mostrar el informe en consola
    Write-Host ""
    Get-Content $informe | ForEach-Object { Write-Host $_ }
    Write-Host ""
    Log "Carpeta del incidente: $caseDir"
    $script:dialogLogFile = $null
}

# ------------------------------------------------------------
#  El vigia: espera a rix.exe, lo vigila, y al morir hace la autopsia
# ------------------------------------------------------------
function Start-Watchdog {
    param([string]$procMonPath = $null)

    $procName = 'rix'
    $seenAlive = $false
    $startedAt = [datetime]::MinValue
    $lastBeat = Get-Date
    $pmlFile = $null
    $extra = @{}

    Log "Vigia activo. Esperando a rix.exe..."
    Log "(Abre el juego Y REPRODUCE EL CRASH. Cierra esta ventana para abortar.)"
    Write-Host ""

    while ($true) {
        # capturar dialogos en foco mientras viva el juego
        try { Watch-Foreground } catch { }

        $p = Get-Process -Name $procName -ErrorAction SilentlyContinue
        if ($p) {
            if (-not $seenAlive) {
                $seenAlive = $true
                $startedAt = Get-Date
                Log "rix.exe ARRANCO (pid $($p.Id)) a las $startedAt"
                Log "Volcando los modulos cargados (con MD5)..."
                Save-ModuleSnapshot -proc $p -destCsv (Join-Path $outDir ("modulos_pid$($p.Id).csv"))
                # MD5 de las criticas para el informe post-mortem:
                $script:dllMd5Snapshot = @{}
                if ($p.Path) {
                    $bin = Split-Path -Parent $p.Path
                    foreach ($dll in @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll')) {
                        $pf = Join-Path $bin $dll
                        if (Test-Path -LiteralPath $pf) {
                            try { $script:dllMd5Snapshot[$dll] = (Get-FileHash -LiteralPath $pf -Algorithm MD5 -ErrorAction Stop).Hash } catch { $script:dllMd5Snapshot[$dll] = '(sin acceso)' }
                        } else { $script:dllMd5Snapshot[$dll] = '(no existe en Bin)' }
                    }
                }

                # iniciar ProcMon si se pidio
                if ($procMonPath) {
                    $pmlFile = Join-Path $outDir ("traza_$(Get-Date -Format 'HHmmss').pml")
                    Log "Iniciando ProcMon (traza de movimientos)..."
                    try {
                        Start-Process -FilePath $procMonPath -ArgumentList "/AcceptEula","/Quiet","/BackingFile","`"$pmlFile`"" -WindowStyle Hidden
                        $extra['ProcMonExe'] = $procMonPath
                        $extra['PmlFile'] = $pmlFile
                    } catch {
                        Log "AVISO: no pude lanzar ProcMon ($_)"
                        $extra['ProcMonExe'] = $null
                    }
                }
            }
            $lastBeat = Get-Date
        } else {
            if ($seenAlive) {
                # el proceso estaba vivo y YA NO ESTA: murio
                $diedAt = Get-Date
                Log "rix.exe MURIO a las $diedAt (vivio $( [math]::Round(($diedAt - $startedAt).TotalSeconds,1) ) s)"
                Start-Sleep -Seconds 3   # darle tiempo a WER para escribir el dump
                Invoke-PostMortem -startedAt $startedAt -diedAt $diedAt -extra $extra
                return
            }
        }

        # latido cada 15 s para que se vea vivo
        if (((Get-Date) - $lastBeat).TotalSeconds -gt 15) {
            $lastBeat = Get-Date
            if ($seenAlive) { Log "...vigilando (rix.exe pid $($p.Id) sigue vivo)" }
        }
        Start-Sleep -Milliseconds 600
    }
}

# ------------------------------------------------------------
#  Historial de todos los crashes conocidos de rix.exe
# ------------------------------------------------------------
function Show-History {
    Log "Buscando TODOS los eventos de rix.exe en el log de aplicacion..."
    $ev = @()
    try {
        $ev = Get-WinEvent -FilterHashtable @{ LogName = 'Application' } -MaxEvents 3000 -ErrorAction SilentlyContinue |
              Where-Object { $_.Message -match 'rix\.exe' }
    } catch { }
    if (-not $ev) {
        Write-Host "No hay eventos de rix.exe en el log de aplicacion." -ForegroundColor Yellow
        Write-Host "O WER esta desactivado, o el crash nunca llego a reportarse (posible"
        Write-Host "manejo interno del engine). El vigia + LocalDumps lo resolvera."
        return
    }
    Write-Host ""
    Write-Host "===== HISTORIAL DE CIERRES DE rix.exe ($($ev.Count) eventos) =====" -ForegroundColor Cyan
    foreach ($e in $ev | Select-Object -First 25) {
        Write-Host ("[{0}] Evento {1} ({2})" -f $e.TimeCreated, $e.Id, $e.ProviderName)
        $m = $e.Message
        if ($m.Length -gt 400) { $m = $m.Substring(0, 400) + '...' }
        Write-Host $m
        Write-Host ""
    }
    $dest = Join-Path $outDir 'historial-crashes.txt'
    $ev | ForEach-Object { "----- $($_.TimeCreated) Evento $($_.Id) [$($_.ProviderName)] -----" + "`r`n$($_.Message)" } |
        Out-File -FilePath $dest -Encoding UTF8
    Write-Host "Historial completo guardado en: $dest"
}

# ------------------------------------------------------------
#  Modo cdb avanzado: lanzar el juego BAJO el debugger y trazar
#  TODAS las excepciones con su stack (sin parar el juego)
#  Solo si tienen Debugging Tools for Windows instalado.
# ------------------------------------------------------------
function Start-CdbTrace {
    $cdb = Found 'cdb.exe'
    if (-not $cdb) {
        Write-Host "cdb.exe no encontrado (Debugging Tools for Windows)." -ForegroundColor Yellow
        Write-Host "Instalalo con: winget install Microsoft.WinDbg  o desde el SDK de Windows."
        return
    }
    $gameExe = Read-Host "Ruta COMPLETA de tu rix.exe del cliente (ej: C:\Juego\Bin\rix.exe)"
    if (-not (Test-Path $gameExe)) { Write-Host "Esa ruta no existe."; return }
    $logPath = Join-Path $outDir ("cdb-traza_$(Get-Date -Format 'HHmmss').txt")
    $gameDir = Split-Path $gameExe
    Write-Host "Lanzando el juego bajo cdb. Toda excepcion quedara con su stack en:"
    Write-Host "  $logPath" -ForegroundColor Green
    Write-Host "Juega y reproduce el crash. Cuando cierre, el log queda en esa ruta."
    & $cdb -g -G -logo $logPath -lines -c "sxe -c '!analyze -v; g' 0xc0000005; sxe -c '!analyze -v; g' 0xc0000374; g" $gameExe
    Write-Host ""
    Write-Host "Traza completa: $logPath"
}

# ------------------------------------------------------------
#  Menu principal
# ------------------------------------------------------------
function Show-Menu {
    Clear-Host
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "   MONITOR RIX - por que se cierra tu cliente" -ForegroundColor Cyan
    Write-Host "   S26 (2026-12-03)   admin: $([bool](([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole('Administrators')))" -ForegroundColor DarkCyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  1) INSTALAR TODO + VIGIA  (recomendado: dumps + modulos +"
    Write-Host "     dialogos + informe al morir. No requiere nada externo)"
    Write-Host "  2) Vigia solo (sin tocar el registro del sistema)"
    Write-Host "  3) Instalar todo + vigia + traza ProcMon (si tienes Sysinternals)"
    Write-Host "  4) Analizar el ultimo crash (eventos + dumps ya existentes)"
    Write-Host "  5) Ver el historial de cierres de rix.exe"
    Write-Host "  6) (avanzado) Lanzar el juego bajo cdb: traza de TODAS las"
    Write-Host "     excepciones con stack (requiere Debugging Tools)"
    Write-Host "  7) Desinstalar LocalDumps (dejar el sistema como estaba)"
    Write-Host "  0) Salir"
    Write-Host ""
    $sel = Read-Host "Elige una opcion"
    switch ($sel) {
        '1' { Install-LocalDumps; Start-Watchdog }
        '2' { Start-Watchdog }
        '3' {
            $pm = Found 'ProcMon64.exe'
            if (-not $pm) { $pm = Found 'ProcMon.exe' }
            if ($pm) {
                Log "ProcMon encontrado: $pm"
                Install-LocalDumps
                Start-Watchdog -procMonPath $pm
            } else {
                Write-Host "ProcMon no encontrado en PATH ni en las rutas tipicas." -ForegroundColor Yellow
                $ruta = Read-Host "Ruta completa de ProcMon64.exe (vacio = sin ProcMon)"
                if ($ruta -and (Test-Path $ruta)) {
                    Install-LocalDumps
                    Start-Watchdog -procMonPath $ruta
                } else {
                    Write-Host "Continuando SIN ProcMon (dumps + informe igual)..."
                    Install-LocalDumps
                    Start-Watchdog
                }
            }
        }
        '4' {
            Invoke-PostMortem -startedAt ([datetime]::Now.AddMinutes(-30)) -diedAt ([datetime]::Now)
        }
        '5' { Show-History }
        '6' { Start-CdbTrace }
        '7' { Uninstall-LocalDumps }
        '0' { return }
        default { Write-Host "Opcion no valida." -ForegroundColor Yellow; Start-Sleep -Seconds 1 }
    }
    Write-Host ""
    Read-Host "Enter para volver al menu"
    Show-Menu
}

Show-Menu
