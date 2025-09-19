#!/usr/bin/env python3
"""
YouTube Video Downloader

This script downloads YouTube videos from a list of URLs in a text file.
It attempts to download 720p MP4 videos, falling back to the highest available
progressive resolution, or DASH video if no progressive stream exists.
"""
import sys
import io
import logging
import os
import time
from typing import List, Optional
from urllib.parse import urlparse, parse_qs
import argparse

from pytubefix import YouTube

# Force stdout/stderr to use UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.detach(), encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.detach(), encoding="utf-8", errors="replace")


# Configure logging
def setup_logging(log_file_path: str = "logs/download_logs.log") -> logging.Logger:
    """Set up logging configuration."""
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file_path)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger(__name__)


# Constants
DEFAULT_OUTPUT_PATH = "downloads"
DEFAULT_RESOLUTION = "720p"
DEFAULT_DOWNLOAD_DELAY = 5  # seconds
MAX_RETRY_ATTEMPTS = 3


def is_valid_url(url: str) -> bool:
    """Validate if the given string is a valid URL."""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def create_output_directory(output_path: str) -> bool:
    """Create the output directory if it doesn't exist."""
    try:
        os.makedirs(output_path, exist_ok=True)
        logger.info(f"Output directory '{output_path}' is ready")
        return True
    except PermissionError:
        logger.error(f"Permission denied: Cannot create directory '{output_path}'")
        return False
    except Exception as e:
        logger.error(f"Failed to create directory '{output_path}': {e}")
        return False


def get_video_stream(yt: YouTube) -> Optional[object]:
    """Get the appropriate video stream for download."""
    try:
        logger.info("Fetching available streams...")
        
        # Try progressive 720p first
        stream = yt.streams.filter(
            progressive=True, file_extension="mp4", res=DEFAULT_RESOLUTION
        ).first()
        
        # Fallback: highest progressive stream available
        if not stream:
            stream = (
                yt.streams.filter(progressive=True, file_extension="mp4")
                .order_by("resolution")
                .desc()
                .first()
            )
        
        # Final fallback: DASH (video-only) highest resolution
        if not stream:
            stream = (
                yt.streams.filter(file_extension="mp4", only_video=True)
                .order_by("resolution")
                .desc()
                .first()
            )
            if stream:
                logger.warning(
                    "No progressive stream found. Selected DASH (video-only) stream. "
                    "Note: This will not contain audio."
                )
        
        return stream
    except Exception as e:
        logger.error(f"Error fetching streams for '{yt.title}': {e}")
        return None


def download_single_video(url: str, output_path: str = DEFAULT_OUTPUT_PATH, delay: int = 0) -> bool:
    """Download a single YouTube video with retry mechanism."""
    url = clean_youtube_url(url)  # Always sanitize URL first
    
    if not is_valid_url(url):
        logger.warning(f"Invalid URL: {url}")
        return False
    
    if not create_output_directory(output_path):
        return False
    
    # Try to download with retry mechanism
    for attempt in range(1, MAX_RETRY_ATTEMPTS + 1):
        try:
            logger.info(f"Processing video (Attempt {attempt}/{MAX_RETRY_ATTEMPTS}): {url}")
            yt = YouTube(url)
            logger.info(f"Title: {yt.title}")
            
            stream = get_video_stream(yt)
            if not stream:
                logger.warning("No suitable streams found")
                return False
            
            # Check if file already exists
            filename = f"{yt.title}.{stream.mime_type.split('/')[-1]}"
            safe_filename = "".join([c for c in filename if c.isalpha() or c.isdigit() or c in [' ', '-', '_', '.']]).rstrip()
            file_path = os.path.join(output_path, safe_filename)
            
            if os.path.exists(file_path):
                logger.info(f"File already exists: {file_path}")
                return True
            
            logger.info(f"Downloading: {stream.resolution}")
            stream.download(output_path=output_path)
            logger.info("Download complete!")
            
            # Add delay after successful download if specified
            if delay > 0:
                logger.info(f"Waiting {delay} seconds before next download...")
                time.sleep(delay)
            
            return True
        except Exception as e:
            logger.error(f"Attempt {attempt} failed for {url}: {e}")
            if attempt < MAX_RETRY_ATTEMPTS:
                logger.info("Retrying...")
                time.sleep(2 ** attempt)  # Exponential backoff
            else:
                logger.error(f"Failed to download {url} after {MAX_RETRY_ATTEMPTS} attempts")
    
    return False


def read_urls_from_file(file_path: str) -> List[str]:
    """Read YouTube URLs from a text file."""
    try:
        urls = []
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and is_valid_url(line):
                    urls.append(line)
        logger.info(f"Read {len(urls)} valid URLs from {file_path}")
        return urls
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        return []
    except Exception as e:
        logger.error(f"Error reading {file_path}: {e}")
        return []


def download_videos_from_file(
    file_path: str,
    output_path: str = DEFAULT_OUTPUT_PATH,
    delay: int = DEFAULT_DOWNLOAD_DELAY,
) -> None:
    """Download YouTube videos from a list of URLs in a file."""
    urls = read_urls_from_file(file_path)
    if not urls:
        logger.warning("No valid URLs to process")
        return
    
    successful_downloads = 0
    failed_downloads = 0
    
    logger.info(f"Starting download session with {len(urls)} videos")
    
    for i, url in enumerate(urls, 1):
        logger.info(f"Processing {i}/{len(urls)}: {url}")
        
        # Add delay before download (except for the first one)
        if i > 1 and delay > 0:
            time.sleep(delay)
        
        if download_single_video(url, output_path, delay=0):  # Delay handled in this function
            successful_downloads += 1
        else:
            failed_downloads += 1
    
    logger.info(
        f"Download session complete. Successful: {successful_downloads}, Failed: {failed_downloads}"
    )


def clean_youtube_url(url: str) -> str:
    """Strip tracking params and standardize YouTube URLs."""
    url = url.strip()
    parsed = urlparse(url)
    
    if parsed.netloc in ["youtu.be", "www.youtu.be"]:
        video_id = parsed.path.lstrip("/")
    elif "youtube.com" in parsed.netloc:
        query = parse_qs(parsed.query)
        video_id = query.get("v", [None])[0]
    else:
        return url
    
    if video_id:
        return f"https://www.youtube.com/watch?v={video_id}"
    return url


def main():
    """Main function to parse arguments and start downloads."""
    parser = argparse.ArgumentParser(description="YouTube Video Downloader")
    parser.add_argument("file_path", nargs="?", default="youtube_urls3.txt",
                        help="Path to the file containing YouTube URLs (default: youtube_urls3.txt)")
    parser.add_argument("-o", "--output", default=DEFAULT_OUTPUT_PATH,
                        help="Output directory for downloaded videos (default: downloads)")
    parser.add_argument("-d", "--delay", type=int, default=DEFAULT_DOWNLOAD_DELAY,
                        help="Delay between downloads in seconds (default: 5)")
    parser.add_argument("-l", "--log-file", default="logs/download_logs.log",
                        help="Path to the log file (default: logs/download_logs.log)")
    
    args = parser.parse_args()
    
    global logger
    logger = setup_logging(args.log_file)
    
    download_videos_from_file(args.file_path, args.output, args.delay)


if __name__ == "__main__":
    main()
