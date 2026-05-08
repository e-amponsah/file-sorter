# File Sorter

File Sorter is a lightweight background app that watches folders and automatically organizes files using configurable rules.

It runs with a system tray icon, a simple settings dashboard, and low ongoing memory usage.

## What It Can Do

- Watch one or many source folders in real time.
- Sort by file extension rules from the Settings UI.
- Route to destination folders with optional date structure (`Year/Month`).
- Handle duplicates with `skip`, `rename`, or `overwrite`.
- Optional metadata routing (toggle per rule in Rules tab):
  - photos to `Camera/<model>` or `Geotagged`
  - music to `Artist/Album`
- Optional archive automation (toggle in Startup tab):
  - auto-extract `.zip` / `.rar`
  - move original archive to configured archive folder
- Optional daily cleanup scheduler (toggle/settings in Startup tab).
- Keep history and logs for traceability.

## Dashboard Tabs

- `Sources`: add/remove watched folders.
- `Rules`: manage extension-based rules, destination folders, date subfolders, metadata sorting, duplicate action.
- `Startup`: launch at login, enable/disable optional automation settings.
- `History`: live event table, clear history, export CSV.

## Tray Menu

- Pause/Resume monitoring
- Open settings
- View history
- Quit

## Config and Data Paths

- App config directory is platform-specific:
  - Windows: `%APPDATA%/filesorter`
  - macOS: `~/Library/Application Support/filesorter`
  - Linux: `${XDG_CONFIG_HOME:-~/.config}/filesorter`
- Main config file: `config.json`
- App log file: `filesorter.log` (rotating, 1MB x 3 backups)
- History export: `history.csv`

## Quick Start (Developers)

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run:

```bash
python main.py
```

## Rule Example

```json
{
  "ext": ".pdf",
  "dest": "/path/to/Finance",
  "date_subfolders": true,
  "on_duplicate": "rename",
  "metadata_sorting": false
}
```

## Build Installers for GitHub Releases

Recommended approach: build standalone app binaries with `PyInstaller` and upload them as GitHub Release assets.

### 1) Install build tool

```bash
pip install pyinstaller
```

### 2) Build executable

Windows:

```bash
pyinstaller --noconfirm --windowed --name FileSorter main.py
```

macOS:

```bash
pyinstaller --noconfirm --windowed --name FileSorter main.py
```

Linux:

```bash
pyinstaller --noconfirm --name file-sorter main.py
```

Output goes to `dist/`.

### 3) Publish on GitHub

- Create a GitHub Release (for example `v1.0.0`).
- Upload built artifacts from `dist/` for each OS.
- Users download the correct artifact and run it directly.

### Optional installer wrappers

- Windows: wrap exe using Inno Setup / NSIS.
- macOS: package `.app` into `.dmg`.
- Linux: package as AppImage / `.deb`.

## Logging and History

- Runtime logs are written to rotating file and console.
- In-memory structured history keeps the latest 500 events.
- History tab refreshes every 5 seconds and can export CSV.

## Current UI vs Config Controls

- Exposed in UI: sources, extension rules, destination picker, date subfolders, metadata sorting, duplicate action, startup at login, auto-unzip, cleanup settings, history table.
- Advanced config key still useful: `archive_dest` (where original archives are moved after extraction).

## Contributing

- Keep changes focused and small.
- Prefer low-overhead solutions and minimal dependencies.
- Test on at least one platform before PR.
- Include clear verification steps in PR description.