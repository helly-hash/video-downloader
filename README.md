# Media Downloader for macOS
A desktop application for downloading video and audio using Python, Tkinter, FFmpeg and yt-dlp.

## Download
[Download Media Downloader for macOS](https://github.com/helly-hash/video-downloader/releases/latest)

## Features

- Download videos in MP4 format
- Extract audio in MP3 format
- Download direct M3U8 and MP4 streams
- Support for YouTube and Pinterest media
- Select a download folder
- Display download logs
- Native macOS application bundle

## Technologies

- Python 3.13
- Tkinter
- FFmpeg
- yt-dlp
- PyInstaller

## Installation

```bash
brew install python@3.13 python-tk@3.13 ffmpeg yt-dlp
```

## Run from source

```bash
python3.13 downloader_gui.py
```

## Build macOS application

```bash
python3.13 -m venv downloader-build
source downloader-build/bin/activate
pip install pyinstaller
pyinstaller --windowed --name Downloader downloader_gui.py
```

The application is generated in `dist/Downloader.app`.
FFmpeg and yt-dlp must remain installed for the application to work.

## Author

helly-hash

Download only media you are authorized to save.
