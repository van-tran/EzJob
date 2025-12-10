import os
import requests
import hashlib
import logging

CACHE_DIR = "image_cache"

if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

def get_cached_path(media_item_id):
    """Returns the path where the image should be stored."""
    # Use a hash of the ID for filename safety, or just the ID if safe
    safe_name = hashlib.md5(media_item_id.encode('utf-8')).hexdigest() + ".jpg"
    return os.path.join(CACHE_DIR, safe_name)

def download_image(url, media_item_id, width=1920, height=1080):
    """
    Downloads an image from Google Photos API URL.
    The URL accepts parameters to resize.
    Appends =w{width}-h{height} to request specific size.
    """
    target_path = get_cached_path(media_item_id)

    # If already cached, just return path
    if os.path.exists(target_path):
        return target_path

    # Construct URL with dimensions
    download_url = f"{url}=w{width}-h{height}"

    try:
        response = requests.get(download_url, stream=True)
        if response.status_code == 200:
            with open(target_path, 'wb') as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)
            logging.info(f"Downloaded {media_item_id}")
            return target_path
        else:
            logging.error(f"Failed to download image: {response.status_code}")
            return None
    except Exception as e:
        logging.error(f"Error downloading image: {e}")
        return None

def clear_cache():
    """Removes all files in cache directory."""
    for f in os.listdir(CACHE_DIR):
        os.remove(os.path.join(CACHE_DIR, f))
