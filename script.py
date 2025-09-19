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

from pytubefix import YouTube

# Force stdout/stderr to use UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.detach(), encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.detach(), encoding="utf-8", errors="replace")




# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/download_logs.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# Constants
DEFAULT_OUTPUT_PATH = "downloads"
DEFAULT_RESOLUTION = "720p"
DOWNLOAD_DELAY = 5  # seconds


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

        if not stream:
            # Fallback: highest progressive stream available
            stream = (
                yt.streams.filter(progressive=True, file_extension="mp4")
                .order_by("resolution")
                .desc()
                .first()
            )

        if not stream:
            # Final fallback: DASH (video-only) highest resolution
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
        logger.error(f"Error fetching streams: {e}")
        return None


def download_single_video(url: str, output_path: str = DEFAULT_OUTPUT_PATH) -> bool:
    """Download a single YouTube video."""
    url = clean_youtube_url(url)  # Always sanitize URL first

    if not is_valid_url(url):
        logger.warning(f"Invalid URL: {url}")
        return False

    if not create_output_directory(output_path):
        return False

    try:
        logger.info(f"Processing video: {url}")
        yt = YouTube(url)
        logger.info(f"Title: {yt.title.encode('utf-8', errors='ignore').decode()}")


        stream = get_video_stream(yt)
        if not stream:
            logger.warning("No suitable streams found")
            return False

        logger.info(f"Downloading: {stream.resolution}")
        stream.download(output_path=output_path)
        logger.info("Download complete!")
        return True
    except Exception as e:
        logger.error(f"Unexpected error downloading {url}: {e}")

    return False


def read_urls_from_file(file_path: str) -> List[str]:
    """Read YouTube URLs from a text file."""
    try:
        urls = []
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    urls.append(line)
        logger.info(f"Read {len(urls)} URLs from {file_path}")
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
    delay: int = DOWNLOAD_DELAY,
) -> None:
    """Download YouTube videos from a list of URLs in a file."""
    urls = read_urls_from_file(file_path)
    if not urls:
        logger.warning("No URLs to process")
        return

    successful_downloads = 0
    failed_downloads = 0

    for i, url in enumerate(urls, 1):
        logger.info(f"Processing {i}/{len(urls)}: {url}")

        if download_single_video(url, output_path):
            successful_downloads += 1
        else:
            failed_downloads += 1

        if i < len(urls):  # No delay after the last one
            logger.info(f"Waiting {delay} seconds before next download...")
            time.sleep(delay)

    logger.info(
        f"Download session complete. Successful: {successful_downloads}, Failed: {failed_downloads}"
    )


def clean_youtube_url(url: str) -> str:
    """Strip tracking params and standardize YouTube URLs."""
    url = url.strip()
    parsed = urlparse(url)
    print(parsed)
    if parsed.netloc in ["youtu.be", "www.youtu.be"]:
        video_id = parsed.path.lstrip("/")
    elif "youtube.com" in parsed.netloc:
        query = parse_qs(parsed.query)
        video_id = query.get("v", [None])[0]
    else:
        return url
    return f"https://www.youtube.com/watch?v={video_id}"


if __name__ == "__main__":
    file_path = "youtube_urls3.txt"
    download_videos_from_file(file_path)
