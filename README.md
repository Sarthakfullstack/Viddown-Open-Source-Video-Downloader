# Viddown — Universal Media Downloader

A clean Windows desktop downloader for video and audio, powered by `yt-dlp` and `CustomTkinter`.

Viddown is built for people who want a simple GUI instead of wrestling with terminal commands. It also includes a Brave/Chrome extension so you can send supported videos straight to the app.

[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader) [![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org) [![Engine](https://img.shields.io/badge/Engine-yt--dlp-red)](https://github.com/yt-dlp/yt-dlp) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## What it does

- Download video in formats such as MP4, MKV, and WebM, including high-resolution options where the source supports them.
- Extract audio as MP3, M4A, FLAC, AAC, WAV, or OPUS.
- Download playlists and batches with custom index ranges.
- Show live download speed and progress.
- Handle subtitles, chapters, thumbnails, and metadata.
- Use bundled FFmpeg helpers without requiring a manual system PATH setup.
- Import browser cookies from Brave, Chrome, Edge, or Firefox for content you are allowed to access.
- Connect to the companion browser extension through a local bridge server.

## Install on Windows

The quickest route is PowerShell:

```powershell
irm https://raw.githubusercontent.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader/main/install.ps1 | iex
```

You can also download the latest executable from [GitHub Releases](https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader/releases/latest).

> Please respect the terms of service and copyright rules of the websites and content you use this with. Only download content you have permission to save.

## Run from source

```bash
git clone https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader.git
cd Viddown-Open-Source-Video-Downloader
pip install -r requirements.txt
python main.py
```

To rebuild the Windows executable:

```bash
build_exe.bat
```

## Browser extension setup

1. Open `brave://extensions/` or `chrome://extensions/`.
2. Turn on **Developer mode**.
3. Click **Load unpacked**.
4. Select this repository's `extension` folder.
5. Start Viddown, then use the extension on supported video pages.

## Project layout

```text
├── main.py                 # App entry point
├── core/                   # Download engine, history, config, FFmpeg, bridge server
├── ui/                     # CustomTkinter app, themes, views, and components
├── extension/              # Manifest V3 browser extension
├── requirements.txt
└── build_exe.bat
```

## License

Released under the [MIT License](LICENSE).

Built by [Sarthak Tiwari](https://github.com/Sarthakbotmfs). If you find a bug or have an idea, open an issue — feedback is welcome.

---

[Back to Sarthak's profile](https://github.com/Sarthakbotmfs) · [Report an issue](https://github.com/Sarthakbotmfs/Viddown-Open-Source-Video-Downloader/issues)
