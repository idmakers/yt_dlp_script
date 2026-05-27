import yt_dlp
import os
import sys

# Standard FFmpeg handling (works for Docker/Linux if installed via apt)
# or fallback to user provided path if needed (but Dockerfile installs it globally)
FFMPEG_LOCATION = None

# Path for cookies file (Netscape format, exported from browser)
COOKIES_FILE = '/app/cookies/cookies.txt'


def _is_bilibili(url):
    return 'bilibili.com' in url or 'b23.tv' in url


def download_video(url, progress_hook=None, output_path=None):
    # Ensure downloads directory exists
    if not output_path:
        output_path = '/mnt/user/concert/YT_download'
    
    os.makedirs(output_path, exist_ok=True)

    # For Bilibili, request best quality (needs cookies for HD)
    if _is_bilibili(url):
        fmt = 'bestvideo+bestaudio/best'
    else:
        fmt = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
    
    ydl_opts = {
        'format': fmt,
        # Merge them into mp4
        'merge_output_format': 'mp4',
        # Output template to downloads folder
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        # Ensure only the video is downloaded, not the whole playlist
        'noplaylist': True,
        # Add headers to avoid some blocking (especially for IG/Threads)
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.bilibili.com/',
        },
        # Ignore errors for playlists/multiple items if one fails
        'ignoreerrors': True,
        # Retry and timeout settings for large files / unstable connections
        'retries': 30,
        'fragment_retries': 30,
        'file_access_retries': 10,
        'socket_timeout': 300,
        # Continue downloading partially downloaded files
        'continuedl': True,
    }

    # Bilibili-specific: disable continuedl and use native downloader
    # continuedl corrupts fragmented .m4s files when resuming from partial downloads
    if _is_bilibili(url):
        ydl_opts['continuedl'] = False
        ydl_opts['overwrites'] = True

    # Use aria2c for non-Bilibili sites only
    # Bilibili uses .m4s DASH format which requires yt-dlp's native downloader
    # to properly handle initialization segments
    if not _is_bilibili(url):
        ydl_opts['external_downloader'] = 'aria2c'
        ydl_opts['external_downloader_args'] = {
            'aria2c': [
                '--max-connection-per-server=16',
                '--split=16',
                '--min-split-size=1M',
                '--max-tries=10',
                '--retry-wait=5',
                '--timeout=120',
                '--connect-timeout=30',
            ]
        }

    # Use cookies file if it exists (required for Bilibili HD)
    if os.path.isfile(COOKIES_FILE):
        ydl_opts['cookiefile'] = COOKIES_FILE
    
    if progress_hook:
        ydl_opts['progress_hooks'] = [progress_hook]

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            # Handle extension change due to merging
            if ydl_opts.get('merge_output_format'):
                base,ext = os.path.splitext(filename)
                # If the current extension is not the target merge format, swap it
                if ext.lower() != '.' + ydl_opts['merge_output_format']:
                     filename = f"{base}.{ydl_opts['merge_output_format']}"

            return True, "Download completed successfully!", filename
    except Exception as e:
        return False, f"An error occurred: {e}", None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("Enter YouTube URL (請輸入影片網址): ")
    
    if url:
        success, message, filepath = download_video(url)
        print(message)
        if filepath:
            print(f"File saved to: {filepath}")
    else:
        print("No URL provided.")
