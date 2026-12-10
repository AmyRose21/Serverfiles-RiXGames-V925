<#
RiXGames S112 - start-live-monitor.ps1
STREAMING EN VIVO de errores + deteccion de muerte del proceso + anuncio de dumps.

Que hace (dejarlo ABIERTO mientras juegas):
 - Cola EN VIVO del RixErrorPop.log CLASIFICADA:
     * ruido de pagefaults (AV READ a direcciones alineadas a pagina, cientos por minuto) -> SOLO un contador
     * lineas LETALES (WRITE a memoria, HEAP_CORRUPTION 0xC0000374, excepciones C++ E06D7363,
       AV dentro de rix.exe, 0xC0000409) -> linea ROJA + beep + snapshot del log
 - Detecta el instante en que rix.exe (o cualquier exe de la carpeta) MUERE.
 - Vigila el Event Log de Windows (Evento 1000: aplicacion + MODULO + codigo + offset = quien lo mato).
 - Vigila C:\RakionCrashes\dumps: aparece un dump -> lo anuncia y lo analiza solo con cdb si esta instalado.
 - Dashboard web EN VIVO: http://localhost:8787  (texto plano: http://localhost:8787/raw)
 - Todo queda grabado en live_log.txt (registro permanente).

RUTA DEL JUEGO: ya viene configurada por defecto (confirmada por el usuario en S112):
  C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin

Uso (PowerShell normal, NO necesita admin; tambien doble clic en 2-INICIAR-MONITOR.bat):
  powershell -ExecutionPolicy Bypass -File .\start-live-monitor.ps1

  (si la ruta por defecto no existe o no tiene rix.exe, intenta auto-localizar rix.exe
   en el Escritorio; puedes forzar otra carpeta con -GameFolder "ruta")

Opcional:
  -BindAll              : dashboard accesible desde otro PC/telefono (ejecutar como admin + abrir puerto en firewall)
  -WithProcDump         : red extra, adjunta ProcDump a los procesos del juego (OJO: si el anti-cheat
                          se queja del debugger, NO lo uses; con LocalDumps basta)
  -CdbPath <ruta>       : cdb.exe manual si no lo encuentra solo
  -LogPaths <rutas>     : vigilar logs concretos
#>
[CmdletBinding()]
param(
    [string]$GameFolder  = '',
    [string[]]$LogPaths  = @(),
    [string]$DumpFolder  = 'C:\RakionCrashes\dumps',
    [string[]]$WatchProcesses = @(),
    [int]$Port           = 8787,
    [switch]$BindAll,
    [switch]$WithProcDump,
    [string]$CdbPath     = '',
    [int]$History       = 400
)

$ErrorActionPreference = 'Continue'
$script:start     = Get-Date
$script:events     = New-Object System.Collections.ArrayList
$script:seenEv     = @{}
$script:lastEvQuery = Get-Date
$script:tails     = @{}
$script:seenDumps = @{}
$script:pendDumps = @{}
$script:analysing = @()
$script:lastAVMod = '?'
$script:noise     = @{}          # modulo -> total sesion (pagefaults NORMALES)
$script:noiseTotal = 0
$script:noiseTimes = @()         # timestamps para tasa ultimo minuto
$script:watchNames = @()
$script:lastPids  = @{}
$script:cdb       = $null
$script:pd        = $null
$script:cycle     = 0
$script:lastSnap  = Get-Date.AddDays(-1)
$script:kitDir    = $PSScriptRoot
$script:liveLog   = Join-Path $script:kitDir 'live_log.txt'
$script:dashFile = Join-Path $script:kitDir 'dashboard.html'
$script:listener  = $null

# ---------------------------------------------------------------- eventos
function Add-Event {
    param([string]$Type = 'INFO', [string]$Msg = '')
    $t = Get-Date -Format 'HH:mm:ss'
    $null = $script:events.Insert(0, [pscustomobject]@{ Time = $t; Type = $Type; Msg = $Msg })
    if ($script:events.Count -gt $History) {
        $script:events.RemoveRange($History, $script:events.Count - $History)
    }
    $fg = 'Gray'; $bg = $null
    switch ($Type) {
        'CRITICAL' { $fg = 'White';  $bg = 'Red' }
        'CRASH'    { $fg = 'White';  $bg = 'Red' }
        'DUMP'     { $fg = 'Yellow' }
        'ANALYSIS' { $fg = 'Green' }
        'WARN'     { $fg = 'Magenta' }
        'LOG'      { $fg = 'DarkGray' }
        default    { $fg = 'Cyan' }
    }
    $line = "[$t][$Type] $Msg"
    try {
        if ($bg) { Write-Host $line -ForegroundColor $fg -BackgroundColor $bg }
        else     { Write-Host $line -ForegroundColor $fg }
    } catch { }
    try { Add-Content -LiteralPath $script:liveLog -Value $line -Encoding UTF8 } catch { }
}

# ---------------------------------------------------------------- utilidades
function Find-Cdb {
    $c = @()
    if ($CdbPath) { $c += $CdbPath }
    try { $c += Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\Debuggers\x86\cdb.exe' } catch { }
    try { $c += Join-Path $env:ProgramFiles       'Windows Kits\10\Debuggers\x86\cdb.exe' } catch { }
    try { $c += Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\Debuggers\x64\cdb.exe' } catch { }
    try { $c += Join-Path $env:ProgramFiles       'Windows Kits\10\Debuggers\x64\cdb.exe' } catch { }
    $gc = Get-Command cdb.exe -ErrorAction SilentlyContinue
    if ($gc) { $c += $gc.Source }
    foreach ($p in $c) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } }
    return $null
}

function Save-LogSnapshots {
    try {
        if (((Get-Date) - $script:lastSnap).TotalSeconds -lt 30) { return }
        $script:lastSnap = Get-Date
        $dir = Join-Path $DumpFolder 'log-snapshots'
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $ts = Get-Date -Format 'yyyyMMdd_HHmmss'
        foreach ($path in @($script:tails.Keys)) {
            try {
                $tail = Get-Content -LiteralPath $path -Tail 120 -ErrorAction SilentlyContinue
                if ($tail) {
                    $dest = Join-Path $dir ('snap-{0}-{1}.txt' -f $ts, (Split-Path $path -Leaf))
                    Set-Content -LiteralPath $dest -Value ($tail -join "`r`n") -Encoding UTF8
                }
            } catch { }
        }
        Add-Event 'INFO' ("Snapshot de logs guardado en {0}" -f $dir)
    } catch { }
}

function Grep-Dictionaries {
    param([string]$Hex)
    if (-not $Hex) { return @() }
    $hits = @()
    $pats = @()
    $pats += $Hex.ToUpper()
    $pats += $Hex.ToLower()
    $pats += ('0x' + $Hex.ToUpper())
    $trimmed = $Hex.TrimStart('0')
    if ($trimmed) { $pats += $trimmed.ToUpper(); $pats += $trimmed.ToLower() }
    foreach ($f in (Get-ChildItem -LiteralPath $script:kitDir -Filter 'DICCIONARIO-*.txt' -ErrorAction SilentlyContinue)) {
        foreach ($p in ($pats | Select-Object -Unique)) {
            try {
                $m = Select-String -LiteralPath $f.FullName -Pattern ([regex]::Escape($p)) -ErrorAction SilentlyContinue | Select-Object -First 3
                foreach ($x in $m) { $hits += ('{0}:{1}: {2}' -f $f.Name, $x.LineNumber, $x.Line.Trim()) }
            } catch { }
        }
    }
    return @($hits | Select-Object -First 6)
}

# ---------------------------------------------------------------- cola de logs con CLASIFICADOR
function Add-LogLine {
    param([string]$Source, [string]$Line)
    $l = $Line

    # 1) codigo de excepcion first-chance
    if ($l -match 'code=0xC0000005') {
        $mod = '?'
        if ($l -match 'at ([A-Za-z0-9_\-\.]+)\+0x') { $mod = $Matches[1]; $script:lastAVMod = $mod }
        if ($mod -eq 'rix.exe') {
            Add-Event 'WARN' ("[{0}] AV con EIP dentro de rix.exe (codigo del juego): {1}" -f $Source, $l)
        } else {
            if (-not $script:noise.ContainsKey($mod)) { $script:noise[$mod] = 0 }
            $script:noise[$mod]++
            $script:noiseTotal++
            $script:noiseTimes += (Get-Date)
        }
        return
    }
    # 2) detalle del AV: el que decide si es ruido o letal
    if ($l -match 'AV type=(READ|WRITE) target=(0x[0-9A-Fa-f]+)') {
        $kind = $Matches[1]; $target = $Matches[2]
        if ($kind -eq 'WRITE') {
            Add-Event 'CRITICAL' ("[{0}] ESCRITURA en memoria invalida target={1} (viene de {2}) - ESTO ROMPE EL HEAP" -f $Source, $target, $script:lastAVMod)
            try { [console]::Beep(1400, 200); [console]::Beep(900, 220) } catch { }
            Save-LogSnapshots
            return
        }
        if ($target -notmatch '0000$') {
            Add-Event 'WARN' ("[{0}] AV READ NO alineado a pagina target={1} (de {2}) - sospechoso, NO es demand-paging" -f $Source, $target, $script:lastAVMod)
            return
        }
        return   # READ page-aligned = demand-paging normal -> ruido, ya contado arriba
    }
    # 3) letales inconfundibles
    if ($l -match '0xC0000374|HEAP_CORRUPTION') {
        Add-Event 'CRITICAL' ("[{0}] HEAP CORRUPTION confirmado (0xC0000374): {1}" -f $Source, $l)
        try { [console]::Beep(1400, 250); [console]::Beep(900, 300) } catch { }
        Save-LogSnapshots
        return
    }
    if ($l -match '0xC0000409') {
        Add-Event 'CRITICAL' ("[{0}] FAIL_FAST / stack buffer overrun (0xC0000409): {1}" -f $Source, $l)
        try { [console]::Beep(1400, 250) } catch { }
        Save-LogSnapshots
        return
    }
    if ($l -match '0xE06D7363|MSVC_CPP') {
        Add-Event 'WARN' ("[{0}] Excepcion C++ del motor (E06D7363 / throw): {1}" -f $Source, $l)
        return
    }
    if ($l -match 'EIP=0x0{4,8}\b|EIP=0x00000000') {
        Add-Event 'CRITICAL' ("[{0}] LLAMADA A PUNTERO NULL (EIP=0): {1}" -f $Source, $l)
        try { [console]::Beep(1400, 250) } catch { }
        return
    }
    # 4) resto (headers, config, etc.)
    Add-Event 'LOG' ('[{0}] {1}' -f $Source, $l)
}

function Init-Logs {
    if ($LogPaths -and $LogPaths.Count -gt 0) {
        $files = @()
        foreach ($p in $LogPaths) {
            if (Test-Path -LiteralPath $p -PathType Container) {
                $files += @(Get-ChildItem -LiteralPath $p -Filter '*.log' -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
            } elseif (Test-Path -LiteralPath $p) { $files += (Resolve-Path -LiteralPath $p).Path }
        }
    } else {
        $files = @()
        if (Test-Path -LiteralPath $GameFolder) {
            $files = Get-ChildItem -LiteralPath $GameFolder -Recurse -Depth 2 -File -ErrorAction SilentlyContinue |
                Where-Object { $_.Extension -ieq '.log' } |
                Sort-Object LastWriteTime -Descending |
                Select-Object -First 10 -ExpandProperty FullName
        }
    }
    foreach ($f in $files) {
        if (Test-Path -LiteralPath $f) {
            $script:tails[$f] = @{ Pos = (Get-Item -LiteralPath $f).Length; Enc = $null }
            Add-Event 'INFO' ("Vigilando log EN VIVO (solo lineas nuevas): {0}" -f $f)
        }
    }
}

function Read-Tail {
    param([string]$Path)
    try {
        $st = $script:tails[$Path]
        if (-not $st) { return }
        $fi = Get-Item -LiteralPath $Path -ErrorAction SilentlyContinue
        if (-not $fi) { return }
        $len = $fi.Length
        if ($len -lt $st.Pos) {
            $st.Pos = $len
            Add-Event 'INFO' ("El log se recreo (se reinicio el juego?): {0}" -f (Split-Path $Path -Leaf))
            return
        }
        if ($len -le $st.Pos) { return }
        if (-not $st.Enc) {
            $head = New-Object byte[] 4
            $fs0 = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
            try { $null = $fs0.Read($head, 0, 4) } finally { $fs0.Close() }
            if ($head[0] -eq 0xFF -and $head[1] -eq 0xFE)      { $st.Enc = [System.Text.Encoding]::Unicode }
            elseif ($head[0] -eq 0xEF -and $head[1] -eq 0xBB)   { $st.Enc = [System.Text.Encoding]::UTF8 }
            else                                                { $st.Enc = [System.Text.Encoding]::Default }
        }
        $take = $len - $st.Pos
        if ($take -gt 262144) { $take = 262144 }
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
        try {
            $null = $fs.Seek($st.Pos, 'Begin')
            $buf = New-Object byte[] $take
            $read = $fs.Read($buf, 0, $take)
            if ($read -gt 0) {
                $st.Pos = $st.Pos + $read
                $text = $st.Enc.GetString($buf, 0, $read)
                foreach ($ln in ($text -split "`r?`n")) {
                    $ln = $ln.TrimEnd()
                    if ($ln.Length -gt 0) { Add-LogLine -Source (Split-Path $Path -Leaf) -Line $ln }
                }
            }
        } finally { $fs.Close() }
    } catch { }
}

# ---------------------------------------------------------------- eventos de Windows (QUIEN LO MATO)
function Poll-Events {
    $from = $script:lastEvQuery
    $script:lastEvQuery = Get-Date
    $evs = @()
    try {
        $evs = Get-WinEvent -FilterHashtable @{ LogName = 'Application'; Id = @(1000, 1001); StartTime = $from } -ErrorAction SilentlyContinue
    } catch { }
    foreach ($e in @($evs | Sort-Object TimeCreated)) {
        if (-not $e.RecordId) { continue }
        if ($script:seenEv.ContainsKey($e.RecordId)) { continue }
        $script:seenEv[$e.RecordId] = $true
        if ($e.Id -eq 1000) {
            $app = '-'; $mod = '-'; $exc = '-'; $off = '-'
            try {
                if ($e.Properties -and $e.Properties.Count -ge 8) {
                    $app = [string]$e.Properties[0].Value
                    $mod = [string]$e.Properties[3].Value
                    $exc = [string]$e.Properties[6].Value
                    $off = [string]$e.Properties[7].Value
                }
            } catch { }
            if ($app -eq '-') {
                $msg = ''
                try { $msg = (($e.Message -split "`r?`n") | Where-Object { $_ } | Select-Object -First 3) -join ' | ' } catch { }
                $app = $msg
            }
            Add-Event 'CRASH' ("EVENTO 1000 - CRASH de aplicacion: {0} | MODULO CON ERRORES: {1} | EXCEPCION: {2} | OFFSET: {3}" -f $app, $mod, $exc, $off)
            try { [console]::Beep(1200, 250) } catch { }
            Save-LogSnapshots
        } else {
            $snip = ''
            try { $snip = (($e.Message -split "`r?`n") | Where-Object { $_ } | Select-Object -First 2) -join ' | ' } catch { }
            Add-Event 'CRASH' ("WER report: {0}" -f $snip)
        }
    }
}

function Load-History {
    Add-Event 'INFO' 'Buscando crashes de los ultimos 3 dias en el registro de Windows...'
    $evs = @()
    try {
        $evs = @(Get-WinEvent -FilterHashtable @{ LogName = 'Application'; Id = @(1000, 1001); StartTime = (Get-Date).AddDays(-3) } -ErrorAction Stop |
            Sort-Object TimeCreated -Descending | Select-Object -First 25)
    } catch { }
    foreach ($e in $evs) {
        $script:seenEv[$e.RecordId] = $true
        if ($e.Id -eq 1000) {
            $app = '-'; $mod = '-'; $exc = '-'
            try {
                if ($e.Properties -and $e.Properties.Count -ge 8) {
                    $app = [string]$e.Properties[0].Value
                    $mod = [string]$e.Properties[3].Value
                    $exc = [string]$e.Properties[6].Value
                }
            } catch { }
            Add-Event 'CRASH' ("[HISTORICO] {0}  MODULO={1}  EXCEPCION={2}" -f $app, $mod, $exc)
        }
    }
    Add-Event 'INFO' ("Historico cargado: {0} evento(s) (max 25)" -f $evs.Count)
}

# ---------------------------------------------------------------- vigilancia de procesos
function Init-Watch {
    if ($WatchProcesses -and $WatchProcesses.Count -gt 0) {
        $script:watchNames = $WatchProcesses
    } else {
        if (Test-Path -LiteralPath $GameFolder) {
            $script:watchNames = @(Get-ChildItem -LiteralPath $GameFolder -Filter *.exe -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name)
        }
        if ($script:watchNames -notcontains 'rix.exe') { $script:watchNames += 'rix.exe' }
    }
    Add-Event 'INFO' ("Procesos vigilados: {0}" -f ($script:watchNames -join ', '))
}

function Poll-Processes {
    foreach ($name in $script:watchNames) {
        $short = [System.IO.Path]::GetFileNameWithoutExtension($name)
        $procs = @()
        try { $procs = @(Get-Process -Name $short -ErrorAction SilentlyContinue) } catch { }
        $nowPids = @($procs | ForEach-Object { $_.Id })
        $prev = @()
        if ($script:lastPids.ContainsKey($name)) { $prev = @($script:lastPids[$name]) }
        foreach ($d in ($prev | Where-Object { $nowPids -notcontains $_ })) {
            Add-Event 'CRITICAL' ("MUERTE DE PROCESO: {0} (pid {1}) murio JUSTO AHORA" -f $name, $d)
            try { [console]::Beep(1400, 300) } catch { }
            Save-LogSnapshots
        }
        foreach ($n in ($nowPids | Where-Object { $prev -notcontains $_ })) {
            Add-Event 'INFO' ("Proceso arrancado: {0} (pid {1})" -f $name, $n)
        }
        $script:lastPids[$name] = $nowPids
    }
}

# ---------------------------------------------------------------- dumps + analisis
function Poll-Dumps {
    if (-not (Test-Path -LiteralPath $DumpFolder)) { return }
    $dumps = @()
    try { $dumps = @(Get-ChildItem -LiteralPath $DumpFolder -Filter '*.dmp' -File -ErrorAction SilentlyContinue) } catch { }
    foreach ($d in $dumps) {
        if (-not $script:pendDumps.ContainsKey($d.FullName)) {
            $script:pendDumps[$d.FullName] = $d.Length
            continue
        }
        if ($script:seenDumps.ContainsKey($d.FullName)) { continue }
        $prev = $script:pendDumps[$d.FullName]
        if ($d.Length -eq $prev -and $d.Length -gt 0) {
            $script:seenDumps[$d.FullName] = $true
            Add-Event 'DUMP' ("DUMP DE CRASH capturado: {0} ({1:N0} MB) - grabacion obligatoria OK" -f $d.Name, ($d.Length / 1MB))
            try { [console]::Beep(900, 200) } catch { }
            if ($script:cdb) { Invoke-DumpAnalysis -Dmp $d.FullName }
        } else {
            $script:pendDumps[$d.FullName] = $d.Length
        }
    }
}

function Invoke-DumpAnalysis {
    param([string]$Dmp)
    $out = "$Dmp.txt"
    $sym = Join-Path (Split-Path $DumpFolder -Parent) 'sym'
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $script:cdb
        $psi.Arguments = "-z `"$Dmp`" -y `"$sym`" -logo `"$out`" -c `"!analyze -v; q`""
        $psi.WindowStyle = 'Hidden'
        $p = [System.Diagnostics.Process]::Start($psi)
        $script:analysing += @{ Dump = $Dmp; Out = $out; Proc = $p }
        Add-Event 'INFO' ("Analizando dump en segundo plano: {0}" -f (Split-Path $Dmp -Leaf))
    } catch {
        Add-Event 'WARN' ("No se pudo lanzar cdb sobre {0}: {1}" -f (Split-Path $Dmp -Leaf), $_.Exception.Message)
    }
}

function Poll-Analysis {
    $done = @()
    foreach ($a in $script:analysing) {
        if ($a.Proc.HasExited) {
            $done += $a
            if (Test-Path -LiteralPath $a.Out) {
                $keys = @()
                try {
                    $keys = @(Select-String -LiteralPath $a.Out -Pattern '^(EXCEPTION_CODE|FAULTING_MODULE|MODULE_NAME|IMAGE_NAME|PROCESS_NAME|FAILURE_BUCKET_ID|SYMBOL_NAME|EXCEPTION_FAULTING_ADDRESS)\s*:' -ErrorAction SilentlyContinue |
                        ForEach-Object { $_.Line.Trim() })
                } catch { }
                if ($keys.Count -gt 0) {
                    Add-Event 'ANALYSIS' ("{0} :: {1}" -f (Split-Path $a.Dump -Leaf), ($keys -join ' | '))
                } else {
                    Add-Event 'ANALYSIS' ("Analisis sin campos clave: {0}" -f $a.Out)
                }
                Add-Event 'ANALYSIS' ("Reporte completo: {0}" -f $a.Out)
                try {
                    $raw = Get-Content -LiteralPath $a.Out -Raw -ErrorAction SilentlyContinue
                    if ($raw -match 'EntitiesMP\+0?x?0*([0-9A-Fa-f]{4,8})') {
                        $rva = $Matches[1]
                        Add-Event 'ANALYSIS' ("EntitiesMP.dll RVA = 0x{0} (buscar en DICCIONARIO/CACHE seccion 2.2)" -f $rva)
                        $hits = Grep-Dictionaries -Hex $rva
                        foreach ($h in $hits) { Add-Event 'ANALYSIS' ('DICCIONARIO HIT: {0}' -f $h) }
                    }
                } catch { }
            }
        }
    }
    foreach ($d in $done) {
        $script:analysing = @($script:analysing | Where-Object { $_ -ne $d })
    }
}

# ---------------------------------------------------------------- procdump opcional
function Ensure-Procdump {
    if (-not $WithProcDump) { return }
    if ($script:pd) { return }
    $dir = Join-Path $script:kitDir 'tools'
    $pd = Join-Path $dir 'procdump.exe'
    if (-not (Test-Path -LiteralPath $pd)) {
        try {
            New-Item -ItemType Directory -Force -Path $dir | Out-Null
            $zip = Join-Path $dir 'procdump.zip'
            Add-Event 'INFO' 'Descargando ProcDump (sysinternals)...'
            Invoke-WebRequest -Uri 'https://download.sysinternals.com/files/Procdump.zip' -OutFile $zip -UseBasicParsing
            Expand-Archive -Path $zip -DestinationPath $dir -Force
            Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
        } catch {
            Add-Event 'WARN' ("No se pudo descargar procdump: {0}" -f $_.Exception.Message)
            return
        }
    }
    if (Test-Path -LiteralPath $pd) {
        $script:pd = $pd
        Add-Event 'INFO' ("ProcDump listo: {0}" -f $pd)
    }
}

function Attach-ProcDump {
    if (-not $script:pd) { return }
    $watched = @{}
    try {
        Get-CimInstance Win32_Process -Filter "Name='procdump.exe'" -ErrorAction SilentlyContinue | ForEach-Object {
            $cl = [string]$_.CommandLine
            if ($cl) {
                $toks = $cl.TrimEnd() -split '\s+'
                $n = 0
                if ([int]::TryParse($toks[-1], [ref]$n)) { $watched[$n] = $true }
            }
        }
    } catch { }
    $procs = @()
    try { $procs = @(Get-Process -ErrorAction SilentlyContinue) } catch { }
    foreach ($p in $procs) {
        if ($p.ProcessName -ieq 'procdump') { continue }
        if ($watched.ContainsKey($p.Id)) { continue }
        $pdir = $null
        try { $pdir = $p.Path } catch { }
        if (-not $pdir) { continue }
        if ($pdir.StartsWith($GameFolder, [System.StringComparison]::OrdinalIgnoreCase)) {
            try {
                Start-Process -FilePath $script:pd -ArgumentList @('-accepteula', '-ma', '-e', '-t', [string]$p.Id) -WindowStyle Minimized
                $watched[$p.Id] = $true
                Add-Event 'INFO' ("ProcDump adjuntado a {0} (pid {1})" -f $p.ProcessName, $p.Id)
            } catch {
                Add-Event 'WARN' ("No se pudo adjuntar procdump a {0}: {1}" -f $p.ProcessName, $_.Exception.Message)
            }
        }
    }
}

# ---------------------------------------------------------------- dashboard
function Render-StatusLines {
    $lines = New-Object System.Collections.ArrayList
    foreach ($name in $script:watchNames) {
        $pids = @()
        if ($script:lastPids.ContainsKey($name)) { $pids = @($script:lastPids[$name]) }
        if ($pids.Count -gt 0) {
            $null = $lines.Add(('PROCESO {0}: CORRIENDO pid {1}' -f $name, ($pids -join ',')))
        } else {
            $null = $lines.Add(('PROCESO {0}: abajo (no iniciado o muerto)' -f $name))
        }
    }
    $cut = (Get-Date).AddSeconds(-60)
    $script:noiseTimes = @($script:noiseTimes | Where-Object { $_ -gt $cut })
    $null = $lines.Add (('RUIDO AV demand-paging (NORMAL): {0} en sesion | {1}/min ultimo minuto' -f $script:noiseTotal, $script:noiseTimes.Count))
    if ($script:noise.Keys.Count -gt 0) {
        $null = $lines.Add (('  por modulo: {0}' -f (($script:noise.GetEnumerator() | Sort-Object Value -Descending | ForEach-Object { '{0}={1}' -f $_.Key, $_.Value }) -join ', ')))
    }
    $dcount = 0
    try { $dcount = @(Get-ChildItem -LiteralPath $DumpFolder -Filter '*.dmp' -File -ErrorAction SilentlyContinue).Count } catch { }
    $null = $lines.Add (('DUMPS grabados: {0} en {1}' -f $dcount, $DumpFolder))
    return $lines
}

function Render-Page {
    $status = Render-StatusLines
    $statusHtml = ($status | ForEach-Object { '<div class="st">' + [System.Net.WebUtility]::HtmlEncode($_) + '</div>' }) -join "`n"
    $sb = New-Object System.Text.StringBuilder
    foreach ($ev in @($script:events | Select-Object -First 300)) {
        $color = '#4fc3f7'
        switch ($ev.Type) {
            'CRITICAL' { $color = '#ff5252' }
            'CRASH'    { $color = '#ff1744' }
            'DUMP'     { $color = '#ffb74d' }
            'ANALYSIS' { $color = '#69f0ae' }
            'WARN'     { $color = '#e040fb' }
            'LOG'      { $color = '#90a4ae' }
            default    { $color = '#4fc3f7' }
        }
        $msg = [System.Net.WebUtility]::HtmlEncode($ev.Msg)
        if ($msg.Length -gt 1500) { $msg = $msg.Substring(0, 1500) }
        $null = $sb.AppendLine("<div class='ev' style='color:$color'><span class='tm'>$($ev.Time)</span> <span class='ty'>[$($ev.Type)]</span> $msg</div>")
    }
    $html = @"
<!DOCTYPE html><html><head><meta charset='utf-8'>
<meta http-equiv='refresh' content='30'>
<title>RiX Live Crash Monitor</title>
<style>
body{background:#101418;color:#cfd8dc;font-family:Consolas,'Courier New',monospace;font-size:13px;margin:0;padding:10px}
h1{font-size:15px;color:#fff;margin:0 0 4px 0}
.st{color:#80cbc4;margin:0 0 2px 0}
#feed{white-space:pre-wrap;margin-top:8px;border-top:1px solid #263238;padding-top:6px}
.ev{padding:1px 0;word-break:break-all}
.tm{color:#546e7a}.ty{font-weight:bold}
</style></head><body>
<h1>RiX GAMES - CRASH MONITOR EN VIVO (S112)</h1>
<div id='status'>$statusHtml</div>
<div id='feed'></div>
<script>
function go(){
  fetch('/raw').then(function(r){return r.text()}).then(function(t){
    document.getElementById('feed').innerText = t;
  }).catch(function(){ setTimeout(function(){location.reload()},2000); });
}
setInterval(go, 1000); go();
</script>
</body></html>
"@
    return $html
}

function Send-Http {
    param($ctx)
    try {
        $buf = [byte[]]@()
        if ($ctx.Request.RawUrl -like '/raw*') {
            $txt = (@($script:events | Select-Object -First 250) | ForEach-Object { '[{0}][{1}] {2}' -f $_.Time, $_.Type, $_.Msg }) -join "`n"
            $buf = [System.Text.Encoding]::UTF8.GetBytes($txt)
            $ctx.Response.ContentType = 'text/plain; charset=utf-8'
        } else {
            $buf = [System.Text.Encoding]::UTF8.GetBytes((Render-Page))
            $ctx.Response.ContentType = 'text/html; charset=utf-8'
        }
        $ctx.Response.ContentLength64 = $buf.Length
        $ctx.Response.StatusCode = 200
        $ctx.Response.OutputStream.Write($buf, 0, $buf.Length)
        $ctx.Response.OutputStream.Close()
    } catch {
        try { $ctx.Response.Abort() } catch { }
    }
}

# ---------------------------------------------------------------- arranque
Add-Event 'INFO' '===== RiX LIVE CRASH MONITOR (S112) ====='

# RUTA REAL DEL JUEGO confirmada por el usuario (S112). Prioridad:
# 1) -GameFolder explicito  2) rix.exe junto a este script  3) esta ruta
$script:rutaJuegoPorDefecto = 'C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin'
if (-not $GameFolder) {
    if (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'rix.exe')) { $GameFolder = $PSScriptRoot }
    else { $GameFolder = $script:rutaJuegoPorDefecto }
}
if (-not (Test-Path -LiteralPath (Join-Path $GameFolder 'rix.exe'))) {
    $localizado = $null
    try {
        $desktop = [Environment]::GetFolderPath('Desktop')
        $found = Get-ChildItem -Path $desktop -Recurse -Depth 4 -Filter rix.exe -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { $localizado = $found.DirectoryName }
    } catch { }
    if ($localizado -and (Test-Path -LiteralPath (Join-Path $localizado 'rix.exe'))) {
        $GameFolder = $localizado
        Add-Event 'INFO' ("Cliente auto-localizado en el Escritorio (la ruta configurada no tenia rix.exe): {0}" -f $GameFolder)
    } elseif (-not (Test-Path -LiteralPath $GameFolder)) {
        Add-Event 'WARN' ("No se encontro la carpeta del juego ({0}). El monitor sigue activo: eventos y dumps de Windows se vigilan igual; los logs del juego no." -f $GameFolder)
    } else {
        Add-Event 'WARN' ("La carpeta del juego existe pero no tiene rix.exe dentro ({0}); vigilando sus exes y logs igualmente." -f $GameFolder)
    }
}
Add-Event 'INFO' ("GameFolder: {0}" -f $GameFolder)
Add-Event 'INFO' ("DumpFolder: {0}" -f $DumpFolder)

$script:cdb = Find-Cdb
if ($script:cdb) {
    Add-Event 'INFO' ("cdb encontrado -> analisis AUTOMATICO de dumps ACTIVADO: {0}" -f $script:cdb)
} else {
    Add-Event 'WARN' 'cdb (Debugging Tools for Windows x86) no encontrado: los dumps se graban igual; el analisis automatico queda desactivado. Instala "Debugging Tools for Windows" y vuelve a abrir el monitor.'
}

Load-History
Init-Watch
Init-Logs
Ensure-Procdump

$prefix = "http://localhost:$Port/"
if ($BindAll) { $prefix = "http://+:$Port/" }
try {
    $script:listener = New-Object System.Net.HttpListener
    $script:listener.Prefixes.Add($prefix)
    $script:listener.Start()
    Add-Event 'INFO' ("DASHBOARD EN VIVO: abre http://localhost:$Port/ en el navegador (texto plano: /raw)")
} catch {
    $script:listener = $null
    Add-Event 'WARN' ("No se pudo abrir el puerto {0}: seguira en consola + dashboard.html junto a los scripts" -f $Port)
}

$pending = $null
if ($script:listener) { $pending = $script:listener.BeginGetContext($null, $null) }

try {
    while ($true) {
        if ($script:listener -and $pending) {
            $guard = 0
            while ($pending.AsyncWaitHandle.WaitOne(0) -and $guard -lt 20) {
                $ctx = $script:listener.EndGetContext($pending)
                Send-Http $ctx
                $pending = $script:listener.BeginGetContext($null, $null)
                $guard++
            }
        }
        Poll-Processes
        Poll-Events
        Poll-Dumps
        Poll-Analysis
        foreach ($path in @($script:tails.Keys)) { Read-Tail -Path $path }
        if (($script:cycle % 15) -eq 0) { Attach-ProcDump }
        try { Set-Content -LiteralPath $script:dashFile -Value (Render-Page) -Encoding UTF8 } catch { }
        $script:cycle++
        Start-Sleep -Milliseconds 1200
    }
} finally {
    if ($script:listener) {
        try { $script:listener.Stop(); $script:listener.Close() } catch { }
    }
    Add-Event 'INFO' 'Monitor detenido.'
}
