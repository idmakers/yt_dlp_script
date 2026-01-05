# YouTube Downloader WebUI

A simple, self-hosted web interface for downloading YouTube videos using `yt-dlp`. Built with Python (Flask) and designed to run easily in Docker (specifically optimized for Unraid).

## Features

- **Web Interface**: Clean and simple UI to paste YouTube links.
- **Queue System**: Add multiple videos to the download queue.
- **Real-time Progress**: View download progress (percentage, speed, ETA) in real-time.
- **Custom Download Path**: Option to specify a custom download location.
- **Docker Ready**: Easy deployment with Docker Compose.
- **Unraid Integration**: Includes labels for Unraid WebUI integration.

## Installation & Deployment

### Prerequisites

- Docker and Docker Compose installed on your system.

### Using Docker Compose

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/idmakers/yt_dlp_script.git
    cd yt_dlp_script
    ```

2.  **Start the container:**
    ```bash
    docker-compose up -d --build
    ```

3.  **Access the WebUI:**
    Open your browser and navigate to `http://localhost:5001` (or your server's IP address).

## Configuration

The `docker-compose.yml` file defaults to port `5001`. You can modify the ports and volumes as needed.

### Volumes

- `./downloads`: Default download directory within the container.
- `/mnt/user/concert/YT_download`: Volume mapping for specific Unraid use cases (or your preferred large storage path).

### Environment Variables

- `TZ`: Set the timezone (default: `Asia/Taipei`).

## Usage

1.  Enter the YouTube video URL in the input field.
2.  (Optional) Specify a custom download path if configured.
3.  Click "Add to Queue".
4.  Watch the download progress in the "Active Downloads" section.
5.  Once completed, the file will be available in the configured download directory.

## License

[MIT](LICENSE)
