<h1 align="center">VEYRA</h1>

<p align="center">
  <strong>Track your time. Shape your day.</strong>
</p>

<p align="center">
  A premium desktop activity tracker designed to help you understand your time, build better habits, and stay on track.
</p>

<p align="center">
  <a href="https://github.com/yumethwijesooriya/VEYRA/releases/tag/v1.0.0">Download VEYRA</a> ·
  <a href="https://github.com/yumethwijesooriya/VEYRA/issues">Report an Issue</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.0.0-0969DA?style=flat-square" alt="Version 1.0.0">
  <img src="https://img.shields.io/badge/platform-Windows-0078D4?style=flat-square" alt="Windows">
  <img src="https://img.shields.io/badge/python-3.12-3776AB?style=flat-square" alt="Python 3.12">
  <img src="https://img.shields.io/badge/license-MIT-2EA44F?style=flat-square" alt="MIT License">
  <img src="https://img.shields.io/badge/Scoop-Available-5391FE?style=flat-square" alt="Scoop Available">
</p>

---

## About

**VEYRA** is an offline-first Windows desktop application that brings your daily activities together in one place.

Whether you're studying, working out, playing sports, or managing your daily routine, VEYRA helps you track your activities, monitor your progress, and understand how you spend your time.

Built with Python and PySide6, VEYRA focuses on simplicity, performance, privacy, and a premium user experience.

## Features

| Feature | Description |
|---|---|
| 📚 **Study Tracking** | Organize subjects, lessons, study sessions, marks, and academic progress. |
| 🏋️ **Gym Tracking** | Record exercises, workouts, and personal records. |
| ⚽ **Sports Tracking** | Track sports activities, records, and performance. |
| 📊 **Statistics** | Visualize your activities and progress through graphs. |
| ⏰ **Reminders** | Keep track of important activities and tasks. |
| 🌦️ **Weather** | View weather information and search for cities. |
| 🎨 **Personalization** | Choose between three themes and six wallpapers. |
| 💾 **Backup & Restore** | Back up and restore your local application data. |
| 📁 **CSV Export** | Export your records for external use. |
| 🖥️ **Dashboard** | Access your daily activity information from one place. |

## Screenshots

Explore the VEYRA interface.

### Home Dashboard

![VEYRA Home Dashboard](docs/screenshots/home.png)

### Study Tracking

![VEYRA Study Tracking](docs/screenshots/studies.png)

### Gym Tracking

![VEYRA Gym Tracking](docs/screenshots/gym.png)

### Sports Tracking

![VEYRA Sports Tracking](docs/screenshots/sports.png)

### Statistics & Progress

![VEYRA Statistics](docs/screenshots/statistics.png)

### Personalization & Settings

![VEYRA Settings](docs/screenshots/settings.png)

---

## Installation

### Option 1: Direct Download

1. Visit the [VEYRA Releases](https://github.com/yumethwijesooriya/VEYRA/releases) page.
2. Download `VEYRA-Setup-1.0.0.exe`.
3. Run the installer.
4. Follow the installation instructions.
5. Launch VEYRA from the Windows Start Menu.

### Option 2: Install via Scoop

VEYRA is available through its own Scoop bucket.

**Install:**

```powershell
scoop bucket add veyra https://github.com/yumethwijesooriya/veyra-bucket
scoop install veyra
```

**Update:**

```powershell
scoop update
scoop update veyra
```

**Uninstall:**

```powershell
scoop uninstall veyra
```

**Requirements:** Windows 10/11 (64-bit) and [Scoop](https://scoop.sh/).

**Note:** The installer is currently unsigned. Windows SmartScreen may display a warning. Only run the installer if you trust its source.

### Application Data

Your application data is stored locally in:

`%APPDATA%\ActivityTracker`

Uninstalling VEYRA preserves your existing application data.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core application |
| PySide6 | Graphical user interface |
| SQLite | Local database |
| PyInstaller | Application packaging |
| Inno Setup | Windows installer |
| Open-Meteo API | Weather information |

## Running from Source

### Requirements

- Python 3.12
- Git
- Inno Setup (required only for building the Windows installer)

### Setup

Clone the repository:

```bash
git clone https://github.com/yumethwijesooriya/VEYRA.git
cd VEYRA
```

Create and activate a virtual environment:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run VEYRA:

```powershell
python main.py
```

### Run Tests

```powershell
python -m unittest discover -s tests -t .
```

### Build the Installer

Run:

```powershell
.\build.bat
```

The installer will be generated at:

`installer/output/VEYRA-Setup-1.0.0.exe`

## Privacy & Data

VEYRA is designed with an offline-first approach.

- Activity records are stored locally.
- No account is required.
- Your device location is not automatically accessed.
- Weather information requires an internet connection and uses Open-Meteo.

## Credits & Licenses

- Weather data provided by [Open-Meteo](https://open-meteo.com/).
- Wallpaper photography sourced from Pexels.
- GUI powered by PySide6.

See the [LICENSE](LICENSE) file for the project's MIT License.

**Third-party dependencies and services retain their own licensing terms.** Open-Meteo's free API tier is intended for non-commercial use.

## Contributing

Contributions, suggestions, and bug reports are welcome!

1. Fork the repository.
2. Create a new branch.
3. Make your changes.
4. Run the tests.
5. Submit a pull request.

For bug reports, include steps to reproduce the issue and relevant error messages.

## Developer

**Yumeth Wijesooriya**

[GitHub](https://github.com/yumethwijesooriya) · [Instagram](https://www.instagram.com/yumeth__.mp3/) · [LinkedIn](https://www.linkedin.com/in/yumeth-wijesooriya-535247459/)

---

**VEYRA**

Track your time. Shape your day.
