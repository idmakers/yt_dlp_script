import yt_dlp
import os
import sys

# Standard FFmpeg handling (works for Docker/Linux if installed via apt)
# or fallback to user provided path if needed (but Dockerfile installs it globally)
FFMPEG_LOCATION = None

def download_video(url, progress_hook=None, output_path=None):
    # Ensure downloads directory exists
    if not output_path:
        output_path = '/mnt/user/concert/YT_download'
    
    os.makedirs(output_path, exist_ok=True)
    
    ydl_opts = {
        # Download best video no better than 1080p and best audio
        'format': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]',
        # Merge them into mp4
        'merge_output_format': 'mp4',
        # Merging handled by format selection or post-processing
        # Output template to downloads folder
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        # Ensure only the video is downloaded, not the whole playlist
        'noplaylist': True,
        # Add headers to avoid some blocking (especially for IG/Threads)
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        },
        # Ignore errors for playlists/multiple items if one fails
        'ignoreerrors': True,
    }
    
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
