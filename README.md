# RiXGames Server

(c) 2026 RiXGames LLC. All rights reserved.

This folder is everything you need to run your own RiXGames server on a Windows machine or VPS: the game services, the database file, the configuration files and a small control panel that does the boring parts for you.

If you only read one section, read **Quick start**.

## What you need

- Windows Server 2019 or newer (Windows 10/11 64-bit also works).
- **MariaDB 11.4**, installed as a Windows service.
- The **ASP.NET Core 9 Hosting Bundle** from Microsoft. It includes both .NET runtimes the server uses.
- Windows PowerShell 4.0 or newer (already included in Windows 8.1, Server 2012 R2 and later).

That is all. No Python, no extra tools.

## Quick start

1. Install MariaDB and the .NET 9 Hosting Bundle.
2. Open `Servidor.exe`. Windows will ask for administrator rights; say yes.
3. Press **Install**. It asks for three things:
   - the MariaDB `root` password,
   - the **public IP** of your machine (the one players will connect to),
   - optionally, a password for the web admin panel.
4. Press **Start all**.

When every row shows **Online**, your server is up. Players connect to the IP you entered.

### What Install does

You can press Install again at any time. It never deletes anything and keeps the database password it already created.

1. Checks that .NET 9 and MariaDB are present.
2. Loads `database\rixgames-base.sql`, but only if the `rakion` database has no tables yet. If the database already exists it asks before going on and leaves it alone.
3. Creates the `rixgames` database user with a random password (or keeps the one already in `config\servidor.json`).
4. Writes that password into `config\servidor.json` and `config\worldserver.ini`, and your public IP into `Settings\GameServers.ini`. The web panel password is stored hashed.
5. Optionally opens the game ports in Windows Firewall with two rules, "RiXGames TCP" and "RiXGames UDP". The web panel and MariaDB stay closed.
6. Optionally creates a Windows scheduled task, "RiXGames Server", that starts everything one minute after the machine boots, even if nobody logs in. MariaDB is switched to start automatically.

To undo the firewall rules and the task:

```
schtasks /Delete /TN "RiXGames Server" /F
netsh advfirewall firewall delete rule name="RiXGames TCP"
netsh advfirewall firewall delete rule name="RiXGames UDP"
```

### Reading the panel

Each service shows one of three states:

- **Online**: running and listening on its port.
- **Starting**: the process is alive but the port is not open yet. Give it a few seconds.
- **Offline**: not running.

The list refreshes every 3 seconds. Every service has its own Start and Stop buttons, plus **Start all** and **Stop all**. Stopping a service closes it immediately, so players connected to it are disconnected. **Stop all** does not stop MariaDB; it has its own button.

## Doing it by hand

Everything the panel does can be done manually. This is useful if you prefer to work without the panel.

### The database

`database\rixgames-base.sql` creates the `rakion` database with every table and the game catalogs: items, NPCs, stages, quests, achievements, levels and enchantments. It contains no accounts, characters, inventories, mail or logs.

```
mariadb -u root -p < database\rixgames-base.sql
```

Then create the user the server logs in with, using your own password:

```sql
CREATE USER 'rixgames'@'127.0.0.1' IDENTIFIED BY 'YOUR_PASSWORD';
GRANT ALL ON rakion.* TO 'rixgames'@'127.0.0.1';
```

Never open port 3306 to the Internet.

### Files you edit

| File | What to change |
|---|---|
| `config\servidor.json` | `DbPassword`: the password of the `rixgames` user. |
| `config\worldserver.ini` | `Pass=` under `[DB]`, `[USERDB]` and `[LOGDB]`: the same password. |
| `Settings\GameServers.ini` | `wan=`: the **public IP** of your machine. The Broker hands this IP to players. |

Some setting names inside the event files (`activo`, `ventanas`, `nombre`...) and a few file names (`evento-*.json`) are what the services look for, so leave them as they are. The comments in each file explain the options in English.

The web admin panel password is set with `servidor.ps1 panel-password`. It needs 12 characters or more and is stored hashed in `config\servidor.json`.

The admin panel only listens on `127.0.0.1:18081`. Open it from the server itself, for example through Remote Desktop. Never expose it to the Internet.

### Starting and stopping

The panel buttons call `servidor.ps1`, which you can also run yourself from a PowerShell window in this folder:

```
powershell -ExecutionPolicy Bypass -File servidor.ps1 start
powershell -ExecutionPolicy Bypass -File servidor.ps1 stop
powershell -ExecutionPolicy Bypass -File servidor.ps1 status
```

Logs go to the `logs\` folder. MariaDB runs on its own, as a Windows service.

`start`, `stop`, `restart` and `status` can take a single service: `Broker`, `World`, `Buddy`, `Authentication` or `Panel`. For example:

```
powershell -ExecutionPolicy Bypass -File servidor.ps1 restart World
```

## Ports to open in the firewall

| Port | Protocol | Service |
|---|---|---|
| 40706 | TCP | Broker (world list) |
| 40708 | TCP | World |
| 40708-40709 | UDP | World (matches) |
| 8600 and 8604 | TCP and UDP | Buddy (friends and messaging) |
| 18080 | TCP | Authentication (log in and create accounts from the launcher). Only needed for players on other PCs, see below. |
| 40710 | TCP | Ladder (only if you turn it on) |

**Ladder** ships turned off. To enable it, set `Port=40710` in the `[Ladder]` section of `worldserver.ini` and `ladderport=40710` in `Settings\GameServers.ini`. Restart the Broker and the World afterwards. The Ladder button only shows up in the client when both values are set.

**Events** also ship turned off. Switch them on from the web admin panel, or by setting `"activo": true` in the matching file under `config\`.

## Where the server listens

`ListenIP` in the `[Server]` section of `worldserver.ini` decides which address the World (TCP, UDP and Ladder) and the Buddy listen on:

- `0.0.0.0` (the default here) means all network cards. A VPS needs this so players from outside can connect.
- `127.0.0.1` means this machine only, which is handy for testing.
- The IP of one specific network card also works.

If the line is missing, `127.0.0.1` is used. The Broker listens on the `ip=` value in `Settings\Settings.ini` (shipped as `0.0.0.0`).

### Authentication

Authentication (the web service behind the launcher's log in and Create account buttons) listens on `127.0.0.1:18080` by default, set by `AutenticacionUrl` in `config\servidor.json`. That only works for a launcher on the same PC as the server.

To let players on other PCs log in:

1. Set `"AutenticacionUrl": "http://0.0.0.0:18080"` in `config\servidor.json` and restart the server (or just Authentication).
2. Open TCP port 18080 in the Windows Firewall and, on a VPS, in the provider's firewall too.
3. Set `authUrl` in the client's `launcher.json` to your public IP or to a domain that points to it, such as `http://15.204.225.113:18080/launcherlogin.php` or `http://login.your-domain.com:18080/launcherlogin.php`.

With plain `http://` the account name and password travel unencrypted. If you want them encrypted, keep `AutenticacionUrl` on `127.0.0.1`, put a reverse proxy with an HTTPS certificate in front of it (Caddy, nginx or IIS, for example) and use `https://YOUR-DOMAIN/launcherlogin.php` in `launcher.json`.

## Game Masters

A character is a GM when its account has `Authority` above 0 in the `user` table (1 Moderator, 2 Game Master, 3 Administrator), for example `UPDATE user SET Authority=2 WHERE id='account_name';`. The rank is read at log in, so log out and back in after changing it. In rooms a GM shows as "[GM]Name" and cannot be kicked by the host.

To watch a match as a spectator, type `/observer` (or `/spectator`) in the channel or room chat before joining a room. It toggles on and off, only works for GMs, and applies to the next room you join (not to Ladder rooms).

## Chinese text

The server and the client ship with the game's original text (`original`). Simplified Chinese can be turned on: players can then read and write Chinese in chat, whispers, the megaphone, room names, clan notes and mail, and English text keeps working as before. To turn it on, change these two files:

| Where | File | Value |
|---|---|---|
| Server | `config\language.json` | `"original"` (default) or `"language": "zh"` for Chinese. Restart the World after changing it. |
| Each client | `Bin\RiXLanguage.ini` | `language=original` (default) or `language=zh`. `font=` picks the font used with Chinese (SimSun by default). |

Both sides must use the same value. If only one of them uses `zh`, Chinese text shows up as `?` or garbage. When the World starts with Chinese on, `logs\world.log` shows `game text: zh (gb2312)`.

- To type Chinese, add **Chinese (Simplified)** with the **Microsoft Pinyin** keyboard in Windows settings, then switch keyboards with Win+Space. To only read Chinese you need nothing else.
- Account, character and clan names stay letters, numbers and underscores.
- The game's menus and messages in Chinese come in `language.txt` (see the client README). That file goes inside `Rakion.xfs`, so importing it changes the client fingerprint: approve it as explained below.

### Switching to Chinese, step by step

1. Stop the server (`.\servidor.ps1 stop`).
2. In `config\language.json`, change `"language": "original"` to `"language": "zh"`.
3. On every player's PC, open `Bin\RiXLanguage.ini` in the game folder and change `language=original` to `language=zh`.
4. Optional, for menus and messages in Chinese: import `Client\Chinese\datasetup\language.txt` into `Rakion.xfs` and approve the new client fingerprint (see "Clients with edited files" below).
5. Start the server (`.\servidor.ps1 start`) and check that `logs\world.log` shows `game text: zh (gb2312)`.

To go back to the original text, put `original` in both files again and restart the server.

## Clients with edited files

If you change anything inside `Rakion.xfs` (the server IP, for example), the client's fingerprint changes and the server rejects it until you approve the new one. Log in once with the edited client, then click **Approve client MD5** in the panel. The same thing from PowerShell:

```
powershell -ExecutionPolicy Bypass -File servidor.ps1 approve-fingerprint
```

## Folder map

| Folder or file | What it is |
|---|---|
| `Servidor.exe` | The control panel. |
| `servidor.ps1` | The script behind the panel. It starts and stops the services. |
| `services\` | The five services: Broker, World, Buddy, Authentication, Panel. |
| `config\` | Server settings, events and the approved client fingerprints. |
| `Settings\` | Broker settings and the world list. |
| `client-data\` | Game data (items, creatures, levels, stages) the World reads at start-up. |
| `database\` | The SQL file that creates the database. |
| `logs\` | Log files, written while the server runs. |

## Troubleshooting

- **A service shows Offline right after Start.** Open its file in `logs\` (for example `World.err.log`); the last lines usually say why.
- **"You must install .NET" in a log.** The ASP.NET Core 9 Hosting Bundle is missing. Install it and press Start again.
- **The web admin panel does not start.** It needs a password first: run `servidor.ps1 panel-password`, or set one with Install.
- **Players cannot connect from outside.** Check that `wan=` in `Settings\GameServers.ini` is the public IP and that the ports above are open in both the Windows Firewall and your provider's firewall.
- **"Can not Connect UDP Server" on another PC, but the game works on the server itself.** The World tells each client which IP to send game UDP to: the address the client reached it on, or `PublicIP=` under `[UDP]` in `config\worldserver.ini` if you set it. Set `PublicIP=` to your public IP when the server is behind NAT, and open UDP 40708-40709.
- **In a match from different homes, players do not see each other move.** Movement goes player to player over UDP; when a direct path is blocked by a home router, the game sends it through the World on UDP 40709 instead (no Tailscale or VPN needed). Open UDP 40709 and, when the server is behind NAT, set `PublicIP=` under `[UDP]`, then restart the World and have players log in again.
