# YouTube Video Downloader

This is a simple Python script that downloads YouTube videos from a list of URLs. It's designed to be beginner-friendly and handles various video qualities automatically.

## Features

- Downloads YouTube videos in MP4 format
- Automatically selects the best available quality (720p preferred)
- Handles multiple videos from a text file
- Cleans and validates YouTube URLs
- Provides detailed logging of the download process
- Creates a "downloads" folder for saved videos

## How It Works

The script attempts to download videos in this order of preference:
1. 720p MP4 progressive stream (contains both video and audio)
2. Highest available progressive stream (contains both video and audio)
3. Highest quality DASH video stream (video-only, no audio)

## Prerequisites

Before running the script, you'll need to install the required Python packages:

```bash
pip install pytubefix
```

## How to Use

1. Create a text file named `youtube_urls.txt` in the same directory as the script
2. Add one YouTube URL per line in the text file, for example:
   ```
   https://www.youtube.com/watch?v=dQw4w9WgXcQ
   https://youtu.be/dQw4w9WgXcQ
   ```
3. Run the script:
   ```bash
   python script.py
   ```
4. Check the "downloads" folder for your downloaded videos

## URL Handling

The script can handle various types of YouTube URLs and will automatically clean them:

- Full YouTube URLs: `https://www.youtube.com/watch?v=VIDEO_ID`
- Shortened URLs: `https://youtu.be/VIDEO_ID`
- URLs with tracking parameters: `https://www.youtube.com/watch?v=VIDEO_ID&feature=share`

All URLs are automatically standardized to the full YouTube format, and any tracking parameters are removed.

## Understanding the Code

Here's what each part of the script does:

- **URL Validation**: Checks if each URL is a valid YouTube link
- **Directory Creation**: Automatically creates a "downloads" folder if it doesn't exist
- **Stream Selection**: Finds the best available video quality
- **Download Process**: Downloads each video with a delay between downloads to be respectful to YouTube's servers
- **Logging**: Records information about each download attempt in both the console and a log file

## Configuration

You can modify these settings in the script:
- `DEFAULT_OUTPUT_PATH`: Change where videos are saved (default: "downloads")
- `DEFAULT_RESOLUTION`: Preferred video quality (default: "720p")
- `DOWNLOAD_DELAY`: Time between downloads in seconds (default: 5)

## Troubleshooting

- If downloads fail, check the `logs/download_logs.log` file for detailed error messages
- Make sure you have write permissions in the directory where the script is running
- Some videos may not be downloadable due to YouTube restrictions
- If you encounter encoding issues, the script is set to handle UTF-8 characters properly

## Disclaimer

This script is for educational purposes only. Please ensure you have the right to download any content you process with this tool, and respect YouTube's terms of service.