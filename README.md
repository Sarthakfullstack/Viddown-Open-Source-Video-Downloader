# YT-DLP Universal Media Downloader & Brave Extension 🚀

A high-performance, modern, and beautiful media downloader desktop application powered by `yt-dlp` and `customtkinter`, complete with a companion **Brave / Chromium Browser Extension** for seamless one-click downloads across streaming sites.

![Interface](https://img.shields.io/badge/GUI-CustomTkinter-blue) ![Engine](https://img.shields.io/badge/Engine-yt--dlp-red) ![Browser](https://img.shields.io/badge/Extension-Brave%20%2F%20Chrome-orange)

---

## ✨ Features

- 🎬 **Ultra-High Quality Video**: Download up to 4K / 8K / 1080p 60fps in MP4, MKV, or WebM formats.
- 🎵 **Crystal-Clear Audio Extraction**: Extract music in MP3 (up to 320kbps), M4A, FLAC, AAC, WAV, and OPUS.
- 📋 **Batch & Playlist Support**: Download entire YouTube playlists, channels, or paste multi-line URL batches with custom range selection.
- 📝 **Subtitles & Captions**: Download and embed multi-language subtitles and auto-generated captions into MP4/MKV.
- 🖼 **Metadata & Cover Art**: Automatically embed high-resolution thumbnail album covers, video chapters, and ID3 tags.
- ⚡ **Built-in FFmpeg**: Automatically bundled and configured via `imageio-ffmpeg` — zero complex PATH setup needed!
- 🔐 **Age-Restricted & Member Videos**: Seamless browser cookie integration (Brave, Chrome, Edge, Firefox).
- 📜 **Searchable History**: Quick file management with "Play", "Show in Folder", and "Copy Link" shortcuts.
- 🌐 **Brave Browser Extension**: Native-style on-page "Download" buttons and right-click context menus on YouTube, Twitch, TikTok, Vimeo, and any video stream on the web!

---

## 🚀 Quick Start

### Option A: Run Standalone Executable (No Python Required)
You can directly run the pre-compiled standalone executable located in the `dist` folder:
- **[`dist/YT-DLP Universal Downloader.exe`](file:///c:/Users/SarthakIG/Documents/%F0%9F%90%8D%20Python%20Projects/Youtube%20Video%20Downloader/dist/YT-DLP%20Universal%20Downloader.exe)**

### Option B: Run via Python / Batch Script
Double-click **`run.bat`** or execute:
```bash
pip install -r requirements.txt
python main.py
```

### Rebuilding the Executable
If you modify any source code, simply run **`build_exe.bat`** to generate a fresh `.exe`.

---

## 🧩 Installing the Brave / Chrome Extension

You can load the companion browser extension into **Brave**, **Google Chrome**, or **Microsoft Edge** in seconds:

1. Open Brave and go to **`brave://extensions/`** (or `chrome://extensions/` in Chrome).
2. Enable the **"Developer mode"** toggle in the top-right corner.
3. Click the **"Load unpacked"** button in the top-left corner.
4. Select the **`extension`** folder inside this project directory:
   ```
   Youtube Video Downloader\extension
   ```
5. Done! The **YT-DLP Downloader** extension will now appear in your browser toolbar, and native download buttons will be added to video streams on YouTube, Twitch, TikTok, and more.

---

## 🛠 Project Structure

```
Youtube Video Downloader/
├── main.py                     # Main application entry point
├── requirements.txt            # Python dependencies
├── run.bat                     # Windows one-click launcher
├── README.md                   # Full documentation
├── core/
│   ├── config.py              # Settings persistence & defaults
│   ├── history.py             # Download history manager
│   ├── ffmpeg_helper.py       # FFmpeg auto-detection & path resolution
│   ├── info_fetcher.py        # Async stream info & format extraction
│   ├── downloader.py          # yt-dlp download engine with hooks
│   └── bridge_server.py       # Local HTTP bridge server for extensions
├── ui/
│   ├── app.py                 # Main Window & Sidebar navigation
│   ├── theme.py               # Color palettes & styling
│   ├── components/            # Reusable UI cards & async thumbnail loaders
│   └── views/                 # Downloader, Batch, History, Settings, Logs
└── extension/
    ├── manifest.json          # Manifest V3 configuration
    ├── popup.html / .js / .css# Extension popup interface
    ├── content.js / .css      # On-page video stream injector
    ├── background.js          # Context menus & background service worker
    └── icons/                 # High-resolution extension icons
```

---

## ⚙️ Configuration & Settings

All settings can be customized directly from the **Settings** tab in the desktop application:
- **Default Output Folder & Filename Templates**
- **Preferred Video Resolution & Codec**
- **Default Audio Format & Bitrate**
- **Subtitle Languages & Embedding Preferences**
- **Browser Cookie Sources (Brave, Chrome, Edge, Firefox)**
- **Speed Limits & Proxies**
- **Appearance Themes (Dark / Light / System)**
