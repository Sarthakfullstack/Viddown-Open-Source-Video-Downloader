# Viddown — Universal Media Downloader & Browser Extension 🚀

[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![GUI](https://img.shields.io/badge/GUI-CustomTkinter-1f6feb)](https://github.com/TomSchimansky/CustomTkinter)
[![Engine](https://img.shields.io/badge/Engine-yt--dlp-red)](https://github.com/yt-dlp/yt-dlp)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A high-performance, modern, and beautiful desktop media downloader powered by `yt-dlp` and `customtkinter`, featuring a real-time speed meter and a companion **Brave / Chromium Browser Extension** for 1-click video and audio downloads across 1,000+ streaming sites.

---

## ⚡ Instant One-Line Install (PowerShell)

Open **PowerShell** on your Windows PC and paste this single command:

```powershell
irm https://raw.githubusercontent.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader/main/install.ps1 | iex
```

> **What this does automatically:**
> 1. Downloads the latest pre-compiled `Viddown.exe` from GitHub Releases.
> 2. Places it cleanly in `AppData\Local\Programs\Viddown\`.
> 3. Creates **Desktop** and **Start Menu** shortcuts with custom application icons.
> 4. Launches **Viddown** immediately — zero configuration required!

---

## 📦 Other Download Options

| Method | Link / Instructions |
|---|---|
| **Standalone Executable (.exe)** | [Download Latest `Viddown.exe` from Releases](https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader/releases/latest) |
| **Run from Source (Python)** | Clone repository and run `python main.py` |

---

## ✨ Features

- 🎬 **True 4K / 2K / 1080p 60fps Video**: Download crisp video in MP4, MKV, or WebM format with proper H.264 / VP9 / AV1 encoding.
- 🎵 **Crystal-Clear Audio Extraction**: Extract music in MP3 (up to 320kbps), M4A, FLAC, AAC, WAV, or OPUS.
- ⚡ **Live Download Speed Meter & Gauge**: Dedicated dynamic intensity bar displaying instantaneous bandwidth (MB/s) and peak throughput memory.
- 📦 **Zero-Config Built-in FFmpeg & FFprobe**: Bundled automatically via `imageio-ffmpeg` and `static-ffmpeg` — no manual PATH setup needed.
- 🌐 **Brave & Chrome Companion Extension**: Adds a native "⬇ Download" action button directly under YouTube videos and floating pills on Twitch, TikTok, Vimeo, and web video streams.
- 📋 **Batch & Playlist Downloader**: Download entire playlists or channels with custom index range filters (e.g. `1-10` or `1,3,5`).
- 📝 **Subtitles & Metadata**: Embed multi-language subtitles (CC), high-resolution album cover artwork, video chapters, and ID3 tags.
- 🔐 **Members-Only & Age-Gated Content**: 1-click browser cookie importing from **Brave**, **Chrome**, **Edge**, or **Firefox**.

---

## 🧩 Installing the Brave / Chrome Extension

The companion extension enables 1-click downloading right from your browser toolbar, context menu, and video player page:

1. Open Brave and go to **`brave://extensions/`** *(or `chrome://extensions/` in Chrome/Edge)*.
2. Turn ON the **"Developer mode"** toggle in the top-right corner.
3. Click the **"Load unpacked"** button in the top-left.
4. Select the **`extension`** folder inside this repository:
   ```text
   Viddown-Open-Source-Video-Downloader/extension
   ```
5. Done! An action button will appear under YouTube videos to instantly send streams to Viddown.

---

## 🛠️ Run from Source (Developers)

If you prefer to run or modify the source code directly:

```bash
# 1. Clone the repository
git clone https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader.git
cd Viddown-Open-Source-Video-Downloader

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the application
python main.py
```

### Rebuilding the Standalone `.exe`
To compile your own single-file portable Windows executable with custom icon and bundled FFmpeg:
```bash
build_exe.bat
```
The resulting executable will be saved in `dist/Viddown.exe`.

---

## 📁 Repository Structure

```text
Viddown-Open-Source-Video-Downloader/
├── install.ps1                 # One-line PowerShell web installer
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── run.bat                     # Quick Windows runner
├── build_exe.bat               # Executable compiler script
├── icon.ico                    # High-res application icon
├── core/
│   ├── config.py              # Persistent settings manager
│   ├── history.py             # Download history tracker
│   ├── ffmpeg_helper.py       # FFmpeg & FFprobe auto-detector
│   ├── info_fetcher.py        # Stream metadata & format extraction
│   ├── downloader.py          # yt-dlp download engine with speed hooks
│   └── bridge_server.py       # Local HTTP server for extension communication
├── ui/
│   ├── app.py                 # Main Window & navigation router
│   ├── theme.py               # Modern dark theme colors & fonts
│   ├── components/            # ProgressCard, Live Speed Meter, ThumbnailLoader
│   └── views/                 # Downloader, Batch, History, Settings, Logs
└── extension/
    ├── manifest.json          # Manifest V3 extension configuration
    ├── popup.html / .js / .css# Extension popup interface
    ├── content.js / .css      # On-page video stream injector
    ├── background.js          # Context menus & background service worker
    └── icons/                 # High-resolution extension icons
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE) — feel free to use, modify, and distribute.
