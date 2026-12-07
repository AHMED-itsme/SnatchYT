<div align="center">

# ⚡ SnatchYT

**A fast, unobtrusive Windows desktop & system-tray downloader for YouTube and YouTube Music.**

[![Latest Release](https://img.shields.io/github/v/release/AHMED-itsme/SnatchYT?color=7c3aed&label=release)](https://github.com/AHMED-itsme/SnatchYT/releases/latest)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-10b981)](LICENSE)

[**⬇ Download SnatchYT.exe (Latest Release)**](https://github.com/AHMED-itsme/SnatchYT/releases/latest) · [**Report an Issue**](https://github.com/AHMED-itsme/SnatchYT/issues)

</div>

---

## Overview

**SnatchYT** sits quietly in your Windows system tray and watches your clipboard for YouTube, Shorts, Live, Playlist, and YouTube Music links. Copy a URL anywhere and SnatchYT either:

- **Asks First** — pops up a compact always-on-top dialog showing the live-fetched video title, channel, and duration so you can pick **MP4 / MP3**, resolution (**up to 4K**), and target folder, or
- **Auto Downloads** — queues the link silently in the background using your saved defaults and notifies you via native Windows toast notifications.

Prefer pasting links manually? Open the **SnatchYT** dashboard and paste any URL directly into the **Download Queue** bar.

---

## ✨ Key Features

| Feature | Details |
| :--- | :--- |
| **Smart Clipboard Watcher** | Detects `youtube.com`, `youtu.be`, `/shorts/`, `/live/`, `/playlist`, and `music.youtube.com` links. Pause or resume anytime from the sidebar, settings, or tray menu. |
| **Ask First & Auto Modes** | Switch effortlessly between interactive per-video confirmation (with live title/channel preview) and zero-click background downloading. |
| **Manual URL Bar** | Paste video or playlist links straight into the Queue view without touching clipboard monitoring. |
| **Smart Playlist & Mix Handling** | Playlist URLs open an interactive multi-select checklist. Single videos copied from inside a playlist offer a one-click **"Select from Playlist →"** banner without hanging on infinite YouTube Radio mixes (`RD...`). |
| **Up to 4K MP4 & 192 kbps MP3** | Merges high-resolution video + audio streams and extracts clean MP3 audio via **FFmpeg** (with automatic single-stream fallback when FFmpeg is absent). |
| **Cover Art & Channel Folders** | Embeds video thumbnails directly as MP4/MP3 cover art and optionally organizes downloads into channel subfolders. |
| **Concurrent Queue & File Reveal** | Configurable worker pool (`1–8` parallel downloads) with live speed, ETA, **Cancel**, **Retry**, **Clear Finished**, and **Show File** (highlights the file in Windows Explorer). |
| **Searchable SQLite History** | Prevents accidental duplicate clipboard downloads, stores channel & quality metadata, and supports instant search, file reveal, and **Re-download**. |
| **Native Windows Integration** | System tray icon & context menu, Windows 11 toast notifications, **Start with Windows** registry toggle, and **Launch Minimized to Tray**. |

---

## 📥 Quick Install (Standalone `.exe` — No Python Needed)

1. Download **`SnatchYT.exe`** from the [**Latest Release**](https://github.com/AHMED-itsme/SnatchYT/releases/latest).
2. *(Recommended)* Install **FFmpeg** so SnatchYT can merge 1080p/4K streams, convert to MP3, and embed cover art:
   ```powershell
   winget install Gyan.FFmpeg
   ```
3. Launch **`SnatchYT.exe`**.
   - Closing the window hides SnatchYT in your system tray so it keeps watching for links.
   - Enable **Start with Windows** and **Launch minimized to system tray** in **Settings → System** for a seamless background experience.

---

## 🛠️ Run from Source

### Prerequisites
- **Windows 10 / 11**
- **Python 3.11+**
- **FFmpeg** (`winget install Gyan.FFmpeg`)

### Setup

```powershell
git clone https://github.com/AHMED-itsme/SnatchYT.git
cd SnatchYT
pip install -r requirements.txt
python main.py
```

### Build `SnatchYT.exe` Yourself

```powershell
pip install pyinstaller
pyinstaller --noconfirm --clean SnatchYT.spec
```

The standalone executable will be output to `dist\SnatchYT.exe`.

---

## 🗂️ Project Architecture

```text
SnatchYT/
├── main.py                  # Application entry point
├── app.py                   # Main controller, Tkinter event bridge & dialog orchestration
├── config.py                # JSON settings (%APPDATA%\SnatchYT\config.json) & Windows startup
├── database.py              # Thread-safe SQLite history (%APPDATA%\SnatchYT\history.db)
├── downloader.py            # yt-dlp worker pool, FFmpeg detection & metadata helpers
├── clipboard_watcher.py     # Background clipboard poller & smart YouTube URL classifier
├── tray.py                  # System tray icon & thread-safe menu actions
├── myicon.ico               # Application & tray icon
├── SnatchYT.spec            # PyInstaller single-file build specification
├── requirements.txt         # Python dependencies
└── gui/
    ├── style.py             # Color palette, typography & spacing tokens
    ├── sidebar.py           # Navigation sidebar with live queue badge & status toggles
    ├── queue_view.py        # Manual URL bar + live download progress cards
    ├── history_view.py      # Searchable download history with file reveal & re-download
    ├── settings_view.py     # Behavior, media organization & system settings
    ├── about_view.py        # Version info & GitHub link
    ├── ask_dialog.py        # Single-video confirmation popup with live title preview
    └── playlist_dialog.py   # Multi-video playlist checklist popup
```

---

## 🔧 Troubleshooting

- **1080p/4K or MP3 downloads fail**: Ensure FFmpeg is installed (`ffmpeg -version` in a new terminal) or select your `ffmpeg.exe` path manually in **Settings → System**.
- **YouTube changes breaking extraction (when running from source)**: Update `yt-dlp` with:
  ```powershell
  pip install -U yt-dlp
  ```

---

## ⚖️ Disclaimer & License

**SnatchYT** is built strictly for **personal and educational use** — only download videos or audio you own, content licensed under Creative Commons, or media you have explicit permission from the copyright holder to save. Users are solely responsible for complying with YouTube's Terms of Service and applicable local copyright laws.

Created by [**AHMED-itsme**](https://github.com/AHMED-itsme) · Distributed under the [MIT License](LICENSE).
