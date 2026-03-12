# FrameForge

FrameForge is a local Flask web app that generates AI images through Pollinations.ai, converts them into video frames, and assembles MP4 videos with FFmpeg.

## Features

- Prompt input in any language (auto-translated to English before generation)
- Duration options: 10 / 20 / 30 seconds
- FPS options: 6 / 12 / 24
- First-frame thumbnail preview before full generation continues
- Real-time progress updates (frame-by-frame)
- In-browser final video preview and MP4 download
- Gallery of previously generated videos
- Dark modern UI
- Graceful backend and frontend error handling

---

## Project Structure

```text
frameforge/
├── app.py
├── requirements.txt
├── outputs/
├── static/
│   ├── app.js
│   └── styles.css
└── templates/
    └── index.html
```

---

## Windows + VSCode Setup Guide

### 1) Install Python
1. Download Python 3.10+ from https://www.python.org/downloads/windows/
2. During install, enable **"Add Python to PATH"**.

### 2) Install FFmpeg on Windows
#### Option A (winget)
```powershell
winget install Gyan.FFmpeg
```

#### Option B (manual)
1. Download FFmpeg build from https://www.gyan.dev/ffmpeg/builds/
2. Extract to a folder, e.g. `C:\ffmpeg`.
3. Add `C:\ffmpeg\bin` to your system `PATH`:
   - Search **Environment Variables** in Windows
   - Edit **Path** under System variables
   - Add `C:\ffmpeg\bin`
4. Open a new terminal and verify:
```powershell
ffmpeg -version
```

### 3) Open in VSCode
1. Open VSCode
2. **File > Open Folder** and select project folder
3. Open terminal in VSCode (`Ctrl + ``)

### 4) Create and activate virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

### 5) Install dependencies
```powershell
pip install -r requirements.txt
```

### 6) Run the app
```powershell
python app.py
```

Open: `http://localhost:5000`

---

## Notes

- Generated videos and thumbnails are saved under `outputs/`.
- Frame generation calls the free Pollinations endpoint and can be slow during peak usage.
- Ensure FFmpeg is available in PATH, or video assembly will fail.
