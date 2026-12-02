#Requires -Version 4.0
<#
    RiXGames - server control (c) 2026 RiXGames LLC

        .\servidor.ps1 start        starts whatever is not running: Broker -> World -> Buddy -> Authentication -> Panel
        .\servidor.ps1 stop         stops the services in this folder
        .\servidor.ps1 restart      stops and starts again
        .\servidor.ps1 status       status and ports
        (start, stop, restart and status accept one service: Broker, World, Buddy, Authentication or Panel,
         for example .\servidor.ps1 start World)
        .\servidor.ps1 panel-password  changes the administration panel password
        .\servidor.ps1 approve-fingerprint [MD5]  approves the fingerprint of a client with an edited XFS

    MariaDB runs separately (Windows service). The settings are in config\ and Settings\ (see README.md).

#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)] [string] $Accion = 'start',
    [Parameter(Position = 1)] [string] $Valor = ''
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Here = $PSScriptRoot
$Config = Join-Path $Here 'config'
$Logs = Join-Path $Here 'logs'
$Servicios = Join-Path $Here 'services'
$Datos = Join-Path $Here 'client-data'


function Write-Ok   { param([string] $T) Write-Host "  OK    $T" -ForegroundColor Green }
function Write-Warn { param([string] $T) Write-Host "  WARN  $T" -ForegroundColor Yellow }
function Write-Err  { param([string] $T) Write-Host "  ERROR $T" -ForegroundColor Red }

function Get-IniValue([string] $File, [string] $Section, [string] $Key, [string] $Default) {
    $dentro = $false
    foreach ($linea in [IO.File]::ReadAllLines($File)) {
        $t = $linea.Trim()
        if ($t -match '^\[(.+)\]$') { $dentro = $Matches[1] -ieq $Section; continue }
        if ($dentro -and $t -match '^([^;=]+)=(.*)$' -and $Matches[1].Trim() -ieq $Key) { return $Matches[2].Trim() }
    }
    return $Default
}

function Get-Specs {
    $ini = Join-Path $Config 'worldserver.ini'
    $brokerPort = [int](Get-IniValue (Join-Path $Here 'Settings\Settings.ini') 'Server' 'port' '40706')
    $worldPort = [int](Get-IniValue $ini 'Server' 'Port' '40708')
    $buddyPort = [int](Get-IniValue $ini 'Buddy' 'Port' '8600')
    $auth = 'Authentication'
    @(
        [pscustomobject]@{ Name = 'Broker';        Label = 'Broker'; Exe = (Join-Path $Servicios 'Broker\BrokenServer.exe');            Args = @();     Ports = @($brokerPort); Wait = 25 }
        [pscustomobject]@{ Name = 'World';         Label = 'World';  Exe = (Join-Path $Servicios 'World\RakionWorldServer.exe');        Args = @($ini); Ports = @($worldPort);  Wait = 60 }
        [pscustomobject]@{ Name = 'Buddy';         Label = 'Buddy';  Exe = (Join-Path $Servicios 'Buddy\BuddyServer.exe');              Args = @($ini); Ports = @($buddyPort);  Wait = 25 }
        [pscustomobject]@{ Name = 'Authentication'; Label = $auth;    Exe = (Join-Path $Servicios 'Authentication\RakionLauncherWeb.exe'); Args = @();     Ports = @();            Wait = 30 }
        [pscustomobject]@{ Name = 'Panel';         Label = 'Panel';  Exe = (Join-Path $Servicios 'Panel\RakionAdmin.exe');              Args = @();     Ports = @();            Wait = 40 }
    ) | Where-Object { -not $Valor -or $_.Name -ieq $Valor }
}

function Get-Running([string] $Exe) {
    @(Get-Process -ErrorAction SilentlyContinue | Where-Object {
        try { $_.Path -and [string]::Equals($_.Path, $Exe, [StringComparison]::OrdinalIgnoreCase) } catch { $false }
    })
}

function Test-Listening([int] $Port) {
    [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}

function Get-UrlPort([string] $Url) { try { ([Uri]($Url -replace '0\.0\.0\.0', 'localhost')).Port } catch { 0 } }

function Read-ServerConfig {
    $file = Join-Path $Config 'servidor.json'
    if (-not (Test-Path -LiteralPath $file)) { throw ('Missing {0}.' -f $file) }
    $c = Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
    if ([string]::IsNullOrWhiteSpace($c.DbPassword) -or $c.DbPassword -in 'CHANGE_DB_PASSWORD', 'CAMBIAR_CLAVE_BD') {
        throw 'Set the database password in config\servidor.json (DbPassword) and config\worldserver.ini ([DB] Pass), or use Install in Servidor.exe.'
    }
    return $c
}

function Set-Environment {
    $c = Read-ServerConfig
    $env:ConnectionStrings__Rakion = "Server=$($c.DbHost);Port=$($c.DbPort);Database=$($c.DbName);Uid=$($c.DbUser);Pwd=$($c.DbPassword);SslMode=None;AllowPublicKeyRetrieval=True"
    $env:LauncherWeb__Url = [string]$c.AutenticacionUrl
    $env:Admin__Url = [string]$c.PanelUrl
    $env:Admin__PasswordHash = [string]$c.AdminPasswordHash
    Remove-Item Env:Admin__Password -ErrorAction SilentlyContinue

    $buddyPort = [int](Get-IniValue (Join-Path $Config 'worldserver.ini') 'Buddy' 'Port' '8600')
    $env:RAKION_BUDDY_PORTS = "$buddyPort,$($buddyPort + 4)"
    # FIX v4 — sincronizacion automatica de inventario al entrar al servidor (v2.1,
    # CharSelectAutoSync925 fusionado en RakionWorldServer.dll). Al seleccionar
    # personaje — en CADA seleccion, no solo la primera — el servidor repite la
    # secuencia del flujo manual con SUS PAUSAS (cartera 0xE3/0xF4 + ack 0x2C +
    # caja 0xE7 ... 900 ms ... zona activa 0xE7/0x31 ... 150 ms ... cierre 0x2D):
    # el cliente pasa ~1.3 s por el inventario, vuelve solo al lobby y queda
    # sincronizado SIN abrir el inventario a mano.
    # v2.1 corrige el bug del v2.0 ("Move Item. Not Invenotry" con el cliente
    # atascado): los 0x31 se enviaban 2 ms despues del ack 0x2C, antes de que el
    # cliente terminara de abrir su pantalla de inventario; ahora esperan
    # STEP_MS (900 ms = la ventana probada del flujo manual). Si el jugador abre
    # el inventario a mano, el auto-sync se cancela y no le toca su UI.
    # Los mecanismos viejos quedan apagados (el prime abria el panel en el
    # char-select y el "vestido" nunca funciono: el cliente rechaza los 0x31
    # fuera de un panel de inventario).
    $env:RAKION_V925_CHARSEL_PRIME_MS = '-1'        # prime viejo DESACTIVADO (abria el inventario en char-select)
    $env:RAKION_V925_CHARSEL_DRESS_MS = '-1'        # vestido viejo DESACTIVADO (el cliente lo rechazaba)
    $env:RAKION_V925_INVENTORY_ACTIVE_SYNC = '1'    # CLAVE: repintado de zona activa (lo exige RepaintActiveZone925)
    $env:RAKION_V925_LOBBY_AUTO_SYNC = '0'           # v2.1: flash del almacen APAGADO (lo reemplaza el v3.0)
    $env:RAKION_V925_LOGIN_ACTIVE_SYNC = '1'         # v3.1: sincronizacion FLASHLESS al LOGIN y al seleccionar
                                                     # personaje (caja 0xE7 + EQUIPO 0x80|celda via CP1b)
                                                     #       cartera (0xE3/0xF4) + caja completa 0xE7 justo tras el ack
                                                     #       del 0x14. Con el rix.exe CP1 (2026-12-03) el cliente escribe
                                                     #       el modelo SIN abrir el almacen: el personaje aparece VESTIDO
                                                     #       al entrar al canal, sin flash ni dialogo "Move Item".
                                                     #       Sin CP1 el 0xE7 se descarta en silencio (cero riesgo).
    $env:RAKION_V925_LOBBY_AUTO_SYNC_MS = '250'      # v2.1: espera (ms) tras entrar al lobby antes del ack
    $env:RAKION_V925_LOBBY_AUTO_SYNC_STEP_MS = '900' # v2.1: espera entre ack 0x2C y zona activa 0x31 — NO bajar sin
                                                     #       probar: fuera de estado de inventario el cliente abre el
                                                     #       dialogo "Move Item. Not Invenotry" y se atasca
    $env:RAKION_V925_LOBBY_AUTO_SYNC_CLOSE_MS = '150' # v2.1: espera entre la zona activa y el cierre 0x2D
    $env:RAKION_V925_LOBBY_AUTO_CLOSE = '1'          # v2.1: cerrar el panel solo (0x2D) y volver al lobby; '0' lo deja abierto
    $env:RAKION_ITEMS925 = Join-Path $Datos 'items.dat'
    $env:RAKION_CREATURES925 = Join-Path $Datos 'creatures.dat'
    $env:RAKION_WORLD_INI = Join-Path $Config 'worldserver.ini'
    $env:World__IniPath = $env:RAKION_WORLD_INI
    $env:RAKION_SERVER_STATUS_PATH = Join-Path $Here 'estado.runtime.json'
    $env:RAKION_LOG_FILE = Join-Path $Logs 'world.log'
    # "DebugLog": true in config\servidor.json turns on the debug log and the packet trace (logs\packets.log).
    $debug = [bool]$c.DebugLog
    $env:RAKION_PACKET_TRACE = $(if ($debug) { '1' } else { '0' })
    $env:RAKION_LOG_DEBUG = $(if ($debug) { '1' } else { '0' })
    $env:RAKION_PACKET_TRACE_FILE = Join-Path $Logs 'packets.log'
    $env:RAKION_LENIENT_OPCODES = '1'
    $huella = Get-Content -LiteralPath (Join-Path $Config 'huella-base-v925.txt') |
        Where-Object { $_ -match '^\s*[0-9A-Fa-f]{32}\b' } | Select-Object -First 1
    $env:RAKION_CLIENT_FINGERPRINT925 = ($huella.Trim() -replace '^([0-9A-Fa-f]{32}).*$', '$1').ToUpperInvariant()
    $env:RAKION_APPROVED_FINGERPRINTS925 = Join-Path $Config 'huellas-v925.txt'
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    return $c
}

function Invoke-Start {
    $c = Set-Environment
    if (-not (Test-Path -LiteralPath $Logs)) { New-Item -ItemType Directory -Force -Path $Logs | Out-Null }
    $fallos = 0
    foreach ($spec in (Get-Specs)) {
        $ports = $spec.Ports
        if ($spec.Name -eq 'Authentication') { $ports = @(Get-UrlPort $c.AutenticacionUrl) }
        if ($spec.Name -eq 'Panel') { $ports = @(Get-UrlPort $c.PanelUrl) }
        $vivos = Get-Running $spec.Exe
        if ($vivos.Count -gt 0) { Write-Ok ('{0,-14} already running (PID {1})' -f $spec.Label, $vivos[0].Id); continue }
        $opts = @{
            FilePath = $spec.Exe; WorkingDirectory = $Here; PassThru = $true; WindowStyle = 'Hidden'
            RedirectStandardOutput = (Join-Path $Logs ($spec.Name + '.out.log'))
            RedirectStandardError = (Join-Path $Logs ($spec.Name + '.err.log'))
        }
        if ($spec.Args.Count -gt 0) { $opts.ArgumentList = @($spec.Args | ForEach-Object { '"' + $_ + '"' }) }
        # The web panel looks for its wwwroot (styles, logo) next to its .exe, not in this folder.
        if ($spec.Name -eq 'Panel') { $env:ASPNETCORE_CONTENTROOT = Split-Path $spec.Exe }
        $proc = Start-Process @opts
        Remove-Item Env:ASPNETCORE_CONTENTROOT -ErrorAction SilentlyContinue
        $limite = (Get-Date).AddSeconds($spec.Wait)
        $listo = $false
        while ((Get-Date) -lt $limite -and -not $proc.HasExited) {
            if (@($ports | Where-Object { -not (Test-Listening $_) }).Count -eq 0) { $listo = $true; break }
            Start-Sleep -Milliseconds 400
        }
        if ($listo) { Write-Ok ('{0,-14} running (PID {1}) ports {2}' -f $spec.Label, $proc.Id, ($ports -join ',')) }
        else {
            Write-Err ('{0,-14} did not start; check logs\{1}.err.log and logs\{1}.out.log' -f $spec.Label, $spec.Name)
            if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force }
            $fallos++
        }
    }
    if ($fallos -gt 0) { return 2 }
    return 0
}

function Invoke-Stop {
    $orden = @(Get-Specs)
    [array]::Reverse($orden)
    foreach ($spec in $orden) {
        foreach ($p in (Get-Running $spec.Exe)) {
            Write-Host ('  {0,-14} closing PID {1}' -f $spec.Label, $p.Id)
            Stop-Process -Id $p.Id -Force
        }
    }
    Write-Ok 'Services stopped (MariaDB keeps running).'
    return 0
}

function Invoke-Status {
    foreach ($spec in (Get-Specs)) {
        $vivos = Get-Running $spec.Exe
        if ($vivos.Count -gt 0) { Write-Ok ('{0,-14} RUNNING (PID {1})' -f $spec.Label, $vivos[0].Id) }
        else { Write-Warn ('{0,-14} stopped' -f $spec.Label) }
    }
    return 0
}

function Invoke-PanelPassword {
    $exe = Join-Path $Servicios 'Panel\RakionAdmin.exe'
    $uno = Read-Host 'New panel password (12 characters or more)' -AsSecureString
    $dos = Read-Host 'Repeat it' -AsSecureString
    $a = [Runtime.InteropServices.Marshal]::PtrToStringUni([Runtime.InteropServices.Marshal]::SecureStringToGlobalAllocUnicode($uno))
    $b = [Runtime.InteropServices.Marshal]::PtrToStringUni([Runtime.InteropServices.Marshal]::SecureStringToGlobalAllocUnicode($dos))
    if ($a -cne $b) { throw 'The two passwords do not match.' }
    $hash = ($a | & $exe --hash-password) | Select-Object -Last 1
    if ($LASTEXITCODE -ne 0 -or $hash -notmatch '^pbkdf2-sha256\$') { throw 'Could not hash the password (it needs 12 characters or more).' }
    $file = Join-Path $Config 'servidor.json'
    $json = Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
    $json.AdminPasswordHash = $hash
    [IO.File]::WriteAllText($file, ($json | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
    Write-Ok 'Panel password stored hashed in config\servidor.json. Restart with: .\servidor.ps1 restart'
    return 0
}

function Invoke-ApproveFingerprint([string] $Huella) {
    $lista = Join-Path $Config 'huellas-v925.txt'
    $Huella = $Huella.Trim().ToUpperInvariant()
    if (-not $Huella) {
        $log = Join-Path $Logs 'world.log'
        if (Test-Path -LiteralPath $log) {
            $ultima = Select-String -LiteralPath $log -Pattern 'huella v925 no aprobada: ([0-9A-Fa-f]{32})' | Select-Object -Last 1
            if ($ultima) { $Huella = $ultima.Matches[0].Groups[1].Value.ToUpperInvariant() }
        }
    }
    if ($Huella -notmatch '^[0-9A-F]{32}$') { Write-Err 'Give the fingerprint (32 hex) or log in first with the new client.'; return 1 }
    if (Select-String -LiteralPath $lista -Pattern "^\s*$Huella\b" -Quiet) { Write-Ok ('Fingerprint {0} was already approved.' -f $Huella); return 0 }
    Add-Content -LiteralPath $lista -Encoding ASCII -Value ('{0}  # approved {1:yyyy-MM-dd HH:mm}' -f $Huella, (Get-Date))
    Write-Ok ('Fingerprint {0} approved (takes effect on the next login).' -f $Huella)
    return 0
}

$codigo = 0
if ($Valor -and $Accion -match '^(start|stop|restart|status)$' -and
    @('Broker', 'World', 'Buddy', 'Authentication', 'Panel') -notcontains $Valor) {
    Write-Err ('Unknown service: {0} (Broker, World, Buddy, Authentication or Panel).' -f $Valor); exit 1
}
try {
    switch ($Accion.Trim().ToLowerInvariant()) {
        'start' { $codigo = Invoke-Start }
        'stop' { $codigo = Invoke-Stop }
        'restart' { $null = Invoke-Stop; Start-Sleep -Seconds 2; $codigo = Invoke-Start }
        'status' { $codigo = Invoke-Status }
        'panel-password' { $codigo = Invoke-PanelPassword }
        'approve-fingerprint' { $codigo = Invoke-ApproveFingerprint $Valor }
        default { Get-Help $PSCommandPath; $codigo = 1 }
    }
}
catch { Write-Err $_.Exception.Message; $codigo = 1 }
exit $codigo
