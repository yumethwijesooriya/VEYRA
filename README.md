# VEYRA 1.0
Track your time. Shape your day.

Study, gym and sports tracking with graphs, reminders, three themes, weather, backup and CSV export.
Works offline except weather.

## Install
Run `VEYRA-Setup-1.0.0.exe`, then search for VEYRA in the Start Menu. Python is not needed.
To pin it, right-click VEYRA in the Start Menu and choose Pin to taskbar.
The installer is unsigned, so Windows SmartScreen may warn: choose More info, then Run anyway, for a build you made yourself.
Uninstall from Windows Settings > Apps. Your data in `%APPDATA%\ActivityTracker` is kept.

## Build the installer
Either way produces `installer/output/VEYRA-Setup-1.0.0.exe`.

- On your PC: install Python 3.12 and [Inno Setup 6](https://jrsoftware.org/isdl.php), then double-click `build.bat`.
- On GitHub: push this folder to a repository, open Actions, and download the `VEYRA-1.0.0-Windows` artifact.

## Run from source
    pip install -r requirements.txt
    python main.py
    python -m unittest discover -s tests -t .

PySide6 is available under LGPLv3, GPL or a commercial license. Open-Meteo's free API is for non-commercial use.

## Screenshots
Add screenshots here.

## Weather and credits
Weather and city search use [Open-Meteo](https://open-meteo.com/) (no API key; data CC BY 4.0; free tier is for non-commercial use).
Device location is never read; you type a city. Wallpapers are from Pexels, by Agnieszka Taggart, apasaric, Duc Nguyen, Felix Mittermeier (two) and Lara.

## Contributing
Open an issue with steps to reproduce and any terminal error. Run the tests before a pull request.