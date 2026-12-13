# ClipStack

A local Windows clipboard-history manager with a dark desktop interface.

## Features

- Automatically stores copied text in a local SQLite database.
- Search clipboard history.
- Favorites and categories.
- Copy a saved entry back to the clipboard.
- Add manual notes.
- Pause clipboard monitoring at any time.
- Custom ClipStack window and taskbar identity.
- Starts maximized and scales the interface for high-DPI displays.
- Launches through `run.vbs` without a console window.

## Requirements

- Windows 10 or Windows 11
- Python 3.14

## First launch

1. Extract the complete ZIP folder to a normal folder, for example `Documents\ClipStack`.
2. Double-click `setup.bat` once. It creates `.venv` and installs dependencies.
3. After the setup finishes, double-click `run.vbs` to open ClipStack without a black console window.

You can also use `run.bat` as a launcher. The GUI itself runs with `pythonw.exe` and does not keep a console open.

## Build a standalone EXE

After setup, double-click `build_exe.bat`. The executable will be created at `dist\ClipStack.exe` with the ClipStack icon and without a console window. Pin that EXE to the Windows taskbar if you want a dedicated ClipStack taskbar icon.

## Start automatically with Windows

After running `setup.bat` once, double-click `enable_autostart.vbs`. It creates a shortcut in your current Windows user's Startup folder, so ClipStack opens when you sign in. No administrator access is required.

To turn this off, double-click `disable_autostart.vbs`. This only removes ClipStack's Startup shortcut; it does not delete the app or its history.

Autostart launches the app window when you sign in. To avoid opening it automatically, use the disable script.

## Data location

The history is stored locally at `%LOCALAPPDATA%\ClipStack\clipstack.sqlite3`. Removing the project folder does not remove this database.

## Privacy note

ClipStack records text copied to the clipboard while monitoring is enabled. Pause monitoring before copying passwords, recovery codes, or other sensitive information. Nothing is uploaded to a server by this application.

## Tests

Run:

```powershell
.venv\Scripts\python.exe -m unittest -v
```
