# NanUp - High Quality Media Streaming

NanUp is a Flask-based web application designed for uploading, downloading, and streaming high-quality audio (96kHz/24bit) and video files.

## Features

- **High-Res Audio Support**: Supports WAV, FLAC, AIFF, etc.
- **Video Streaming**: Supports MP4, MOV, MKV, etc.
- **Large File Uploads**: Configured to accept files up to 2GB.
- **Simple Interface**: Clean and responsive UI for managing media.

## Prerequisites

- Python 3.x

## Installation

1.  **Create a virtual environment:**
    ```bash
    python -m venv .venv
    ```

2.  **Activate the virtual environment:**
    - Windows:
        ```powershell
        .venv\Scripts\activate
        ```
    - Mac/Linux:
        ```bash
        source .venv/bin/activate
        ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Usage

1.  **Run the application:**
    ```bash
    python app.py
    ```

2.  **Access the app:**
    Open your web browser and go to `http://localhost:5000`.

3.  **Upload & Stream:**
    - Use the "Upload Media" section to upload your high-res files.
    - Click the play button on the audio/video players to stream.
    - Click "Download" to save the file locally.

## Notes

- The upload folder is located at `uploads/`.
- To increase the file size limit further, modify `app.config['MAX_CONTENT_LENGTH']` in `app.py`.
