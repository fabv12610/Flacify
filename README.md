# 🎵 Spotify to Soulseek Auto-Downloader

An automated Python script that takes any public Spotify playlist and downloads the highest-quality audio files directly from Soulseek. It prioritizes lossless formats, automatically skips stalled queues, and neatly organizes everything into clean, individual folders.


##Shout Out

A big thanks to the author of py-soulseek-lib-main, 59de44955ebd for making the soulseek client/server to use.

## ✨ Features

* **Lossless First (With Fallback):** Intelligently scores search results. It will always try to download `.flac`, `.wav`, or `.alac` files first. If no lossless versions are available (or if the users have long queues), it automatically falls back to high-quality `.mp3` or `.m4a` files.
* **Auto-Organization:** No more messy `@@username` subfolders! The script creates a dedicated folder for each song, pulls the audio file out to the main directory, and instantly deletes the leftover junk folders.
* **Smart Queue Bypassing:** Automatically skips users with active queues, stalled transfers, or locked files to keep your downloads moving fast.
* **Ghost-Busting:** Automatically wipes hidden Nicotine+ cache and incomplete download histories on startup so old, failed downloads don't randomly resume in the background.

## 🛠️ Prerequisites

Before you run this, you will need:
1. **Python 3.x** installed on your system.
2. A **Soulseek account** (username and password).

## 🚀 Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git](https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git)
   cd YOUR-REPO-NAME
2. Then open the config.ini and add a username and password into the login and passw section.
3. Run the script and feed either the playlist url or the playlist id.