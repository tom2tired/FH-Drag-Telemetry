# FH Drag Telemetry

**A drag racing timer overlay for Forza Horizon.** It measures 0-100, 100-200, 1/8 mile, 1/4 mile, trap speeds and more – automatically, every time you launch from a standstill. It also saves your best times per car and shows live engine data.

It only reads the game's official **Data Out** telemetry. The game and its files are **not modified**.

---

## Features

- **Automatic timing:** stop completely, wait for **READY**, then launch. Timing starts the moment the car moves.
- **Acceleration:** 0-100, 0-200, 0-300 and 0-400 km/h, plus rolling 100-200, 200-300 and 300-400 km/h (or 0-60, 60-130 … in mph). Intervals are freely configurable.
- **Distances:** 60 ft, 100 m, 1/8 mile, 1000 ft, 400 m, 1/4 mile, 1/2 mile, 1000 m, 1 mile and 2 miles, each with trap speed.
- **Personal bests per car and tune (PI):** with "vs. best" difference, last run and new-PB highlighting.
- **Car info:** car name (≈690 FH6 cars), class/PI, drivetrain, measured peak power, cylinders, rev limit.
- **Live data:** speed, gear, RPM with shift light, throttle and brake bars, steering indicator, power, torque, boost, longitudinal G and wheel slip.
- **Compact mode:** shows only the essentials. One click on the button at the bottom right.
- **Units:** km/h or mph · m or ft · hp, PS or kW · Nm or lb-ft · bar, psi or kPa.
- **Languages:** English and German.
- **Optional sounds** for new personal bests and "ready to launch" (off by default).
- **Global hotkeys** that work while the game is focused (default **O**, **Shift+O**, **Ctrl+O**).
- **Tray icon** to show or hide the overlay, open settings or quit.

## Installation

**Option A – Installer (recommended):** run `FH_Drag_Telemetry_x.y.z_Setup.exe`. No administrator rights are needed.

**Option B – Portable:** unzip `FH_Drag_Telemetry_x.y.z_Portable.zip` anywhere and start `FH Drag Telemetry.exe`.

No Python or other software is required.

> **Windows SmartScreen** may show *"Windows protected your PC"* because the app is new and not code-signed. Click **More info → Run anyway**. Some antivirus programs also flag new, unsigned apps by mistake.

## Game setup (once)

1. In Forza Horizon go to **Settings → HUD and Gameplay → Data Out** and set:
   - **Data Out:** On
   - **Data Out IP Address:** `127.0.0.1`
   - **Data Out IP Port:** `5300`
2. Run the game in **Borderless / Windowed** mode. Windows cannot draw overlays on top of exclusive fullscreen.
3. **Xbox app / Game Pass version only:** Store apps may not send data to your own PC until you allow it. Open **PowerShell as administrator** and run:
   ```
   Get-AppxPackage *forza* | Select Name, PackageFamilyName
   CheckNetIsolation LoopbackExempt -a -n=<PackageFamilyName of Forza Horizon>
   ```
   The Steam version does not need this.

## Usage

| Key (default) | Action |
|---|---|
| **O** | Show / hide overlay |
| **Shift+O** | Reset current run |
| **Ctrl+Shift+O** (press twice) | Reset everything for the current car, including best times |
| **Ctrl+O** | Open settings |
| Drag with left mouse button | Move the overlay |
| Right-click on overlay | Menu: name car, clear best times, settings, quit |
| Tray icon | Left-click: show/hide · Right-click: menu |

All hotkeys can be changed in **Settings → Hotkeys**.

**How a run works:** come to a complete stop → status turns green **"Ready – launch!"** → floor it. The run ends when you brake or stop. Rewinding, pausing or switching cars discards the run, but times measured before that point are kept.

- **Purple** = new personal best · **green** = saved best · **"vs. best"** = difference to your previous best.
- **Power in the car panel** is the highest power measured at full throttle, because the game does not send the rated power. Do one full-throttle pull through the rev range and it will be correct.
- **Unknown car?** Right-click the overlay → **Name this car**.

## Your data

Settings, best times, car names and the log file are stored in
`%APPDATA%\FH Drag Telemetry` (Settings → General → **Open data folder**).
Uninstalling keeps this folder, so your best times survive updates.

**Newer car list:** put an updated `fh6_autos.tsv` (format: `ID<Tab>Name`) into the data folder. It extends and overrides the built-in list.

## Troubleshooting

| Problem | Solution |
|---|---|
| "No data" | Data Out is off, or IP/port do not match. Game Pass: see step 3 above. |
| "Port 5300 unavailable" | Another telemetry tool uses the port. Pick another port in the game and in Settings → Connection. |
| "Hotkey not available" | Another program uses that key. Choose a different one in Settings → Hotkeys. |
| Overlay not visible in game | Use borderless / windowed mode. |
| Run discarded without rewinding | Send me `log.txt` from the data folder. |

## Privacy & safety

- The app only **listens** on a local UDP port (default 5300) for the telemetry the game sends.
- It makes **no internet connections** and sends no data anywhere.
- It does not read or modify game files or game memory.
- Everything it writes (settings, best times, log) stays in `%APPDATA%\FH Drag Telemetry`.

## Building from source

The release files are built from exactly this source code.

**Requirements:** Windows 10/11 (64-bit), [Python 3.14](https://www.python.org/downloads/) from python.org (with the `py` launcher) and [Inno Setup 6](https://jrsoftware.org/isinfo.php) for the installer.

```
powershell -ExecutionPolicy Bypass -File build.ps1
```

The script:
1. creates a local virtual environment `.build-venv` and installs `pyinstaller==6.22.3` and `pillow==13.0.0`,
2. runs the built-in self-test (`fh_drag_overlay.py --selftest`) and stops if it fails,
3. builds the icon from `assets/icon_source.webp`,
4. builds `FH Drag Telemetry.exe` with PyInstaller (one-folder build, `--windowed`),
5. builds the installer with Inno Setup (`installer.iss`),
6. writes `FH_Drag_Telemetry_<version>.zip` (installer + quick-start guide) and `FH_Drag_Telemetry_<version>_Portable.zip` into `release\`.

**Run without building:** `python fh_drag_overlay.py` (add `--demo` for simulated telemetry, `--selftest` to check the timing logic). The app itself only uses the Python standard library; Pillow is only needed for the icon and screenshot tools in `tools\`.

| File | Purpose |
|---|---|
| `fh_drag_overlay.py` | telemetry parsing, timing logic, hotkeys, sounds, entry point |
| `overlay_ui.py` | overlay and settings window (Tkinter) |
| `win_tray.py` | notification-area icon (Win32 API via ctypes) |
| `fh6_autos.tsv` | car ID → name list |
| `build.ps1`, `installer.iss` | build scripts |
| `tools\` | icon, screenshot and Nexus image generators |

## Credits & license

- FH Drag Telemetry – MIT License (see `LICENSE.txt`).
- FH6 car list by Martin Refseth (HDR), MIT License – see `THIRD_PARTY_NOTICES.txt`.

*Unofficial fan-made tool. Not affiliated with Microsoft, Xbox Game Studios, Playground Games or Turn 10 Studios. "Forza" and "Forza Horizon" are trademarks of Microsoft Corporation.*
