# Viddown

A Windows desktop video and audio downloader powered by `yt-dlp` and `CustomTkinter`, paired with a Chromium extension for sending URLs directly to the desktop app.

---

## Features

- Download video in MP4, MKV, and WebM at the highest available resolution supported by the source.
- Extract audio to MP3, M4A, FLAC, AAC, WAV, or OPUS.
- Download playlists and URL batches with custom index ranges.
- Display live transfer speed and progress.
- Embed or download subtitles, chapters, thumbnails, and metadata.
- Bundled FFmpeg support without requiring manual `PATH` configuration.
- Optional cookie import from Brave, Chrome, Edge, or Firefox for authorized content.
- Local bridge server connecting the companion browser extension to the desktop client.

---

## Install on Windows

Run via PowerShell:

```powershell
irm https://raw.githubusercontent.com/Sarthakfullstack/Viddown-Open-Source-Video-Downloader/main/install.ps1 | iex
```

Prebuilt Windows executables are also published under [GitHub Releases](https://github.com/Sarthakfullstack/Viddown-Open-Source-Video-Downloader/releases/latest).

> Respect the terms of service and copyright rules of any platform you use this tool with. Only download media you have permission to save.

---

## Run from Source

```bash
git clone https://github.com/Sarthakfullstack/Viddown-Open-Source-Video-Downloader.git
cd Viddown-Open-Source-Video-Downloader
pip install -r requirements.txt
python main.py
```

To rebuild the standalone Windows executable (`YT-DLP Universal Downloader.spec`):

```bash
build_exe.bat
```

---

## Browser Extension Setup

1. Open `brave://extensions/` or `chrome://extensions/`.
2. Enable **Developer mode**.
3. Click **Load unpacked** and select the `extension/` folder in this repository.
4. Launch Viddown so the local bridge server is running, then send supported video pages from the extension popup.

---

## Project Layout

```text
├── main.py                             # Application entry point
├── core/                               # Download engine, config, history, FFmpeg, local bridge
├── ui/                                 # CustomTkinter interface, themes, views, and widgets
├── extension/                          # Manifest V3 browser extension
├── requirements.txt
├── build_exe.bat
└── YT-DLP Universal Downloader.spec
```

---

## License & Support

Released under the [MIT License](LICENSE). Built by [Sarthak Tiwari](https://github.com/Sarthakfullstack).

<a href="https://buymeachai.ezee.li/Sarthakbroke" target="_blank" rel="noopener noreferrer">
  <img src="https://buymeachai.ezee.li/assets/images/buymeachai-button.png" alt="Buy Me A Chai" width="180">
</a>
