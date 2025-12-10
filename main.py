import os
import sys
import time
import random
import logging
import threading
import pygame

from photos_api import PhotosService
import cache_manager
import scheduler

# Config
ALBUM_TITLE = "Frame"
ROTATION_INTERVAL_MS = 30000  # 30 seconds
CHECK_INTERVAL_MS = 60000     # 1 minute
REFRESH_ITEMS_INTERVAL_MS = 3000000 # 50 minutes (to refresh baseUrls)

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

class PhotoFrameApp:
    def __init__(self):
        # Init PyGame
        pygame.init()
        pygame.mouse.set_visible(False)

        # Setup Screen
        self.display_info = pygame.display.Info()
        self.screen_width = self.display_info.current_w
        self.screen_height = self.display_info.current_h

        # Fullscreen
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height), pygame.FULLSCREEN)
        pygame.display.set_caption("Pi Photo Frame")

        # Font
        self.font = pygame.font.SysFont('Arial', 40)

        # Logic Components
        self.scheduler = scheduler.Scheduler()
        self.photos_service = None
        self.media_items = []
        self.current_image = None
        self.next_image_path = None

        self.running = True
        self.clock = pygame.time.Clock()

        # Events
        self.EVT_NEXT_PHOTO = pygame.USEREVENT + 1
        self.EVT_CHECK_NIGHT = pygame.USEREVENT + 2
        self.EVT_REFRESH_ITEMS = pygame.USEREVENT + 3

        # Start Init in background
        threading.Thread(target=self.initialize_service, daemon=True).start()

        # Timers
        pygame.time.set_timer(self.EVT_NEXT_PHOTO, ROTATION_INTERVAL_MS)
        pygame.time.set_timer(self.EVT_CHECK_NIGHT, CHECK_INTERVAL_MS)
        pygame.time.set_timer(self.EVT_REFRESH_ITEMS, REFRESH_ITEMS_INTERVAL_MS)

    def initialize_service(self):
        try:
            self.show_message("Authenticating...")
            self.photos_service = PhotosService()
            self.fetch_media_items()

            # Prepare first photo immediately
            self.prepare_next_photo()

        except Exception as e:
            logging.error(f"Init Error: {e}")
            self.show_message(f"Error: {e}")

    def fetch_media_items(self):
        """Fetches items from the album. Updates self.media_items thread-safely (mostly)."""
        try:
            logging.info("Refreshing media items list...")
            self.show_message("Updating Library...")
            albums = self.photos_service.list_albums()
            target_album = next((a for a in albums if a.get('title') == ALBUM_TITLE), None)

            if not target_album:
                if albums:
                    target_album = albums[0]
                    logging.warning(f"Album '{ALBUM_TITLE}' not found. Using '{target_album.get('title')}' instead.")
                else:
                    self.show_message("No Albums found!")
                    return

            new_items = self.photos_service.get_media_items(target_album['id'])
            # Filter images
            new_items = [i for i in new_items if 'image' in i.get('mediaMetadata', {})]

            if not new_items:
                self.show_message("No photos in album.")
                return

            self.media_items = new_items
            logging.info(f"Loaded {len(self.media_items)} photos.")
            self.show_message(None) # Clear message if successful

        except Exception as e:
            logging.error(f"Error fetching items: {e}")

    def show_message(self, text):
        """Renders text to the screen."""
        self.status_text = text

    def prepare_next_photo(self):
        """Pick random photo, download, and signal main thread."""
        if not self.media_items:
            return

        item = random.choice(self.media_items)
        path = cache_manager.download_image(item['baseUrl'], item['id'], self.screen_width, self.screen_height)

        if path:
            self.next_image_path = path
        else:
            # If download fails, it might be due to expired baseUrl (if cache miss).
            # We can trigger a refresh if we suspect that.
            logging.warning("Download failed. BaseUrl might be expired.")
            # We could post an event to refresh, but let's just log for now to avoid rapid loops.

    def load_image_surface(self, path):
        try:
            img = pygame.image.load(path)

            # Scale
            img_rect = img.get_rect()
            img_w, img_h = img_rect.width, img_rect.height

            ratio = min(self.screen_width / img_w, self.screen_height / img_h)
            new_w = int(img_w * ratio)
            new_h = int(img_h * ratio)

            img = pygame.transform.smoothscale(img, (new_w, new_h))
            return img
        except Exception as e:
            logging.error(f"Failed to load image surface: {e}")
            return None

    def run(self):
        self.status_text = "Initializing..."

        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False

                elif event.type == self.EVT_CHECK_NIGHT:
                    is_night = self.scheduler.check()
                    if is_night:
                        self.current_image = None

                elif event.type == self.EVT_NEXT_PHOTO:
                    if not self.scheduler.night_mode_active and self.media_items:
                        # Start fetch in thread
                        threading.Thread(target=self.prepare_next_photo, daemon=True).start()

                elif event.type == self.EVT_REFRESH_ITEMS:
                    if not self.scheduler.night_mode_active:
                         threading.Thread(target=self.fetch_media_items, daemon=True).start()

            # Check if a new image is ready from the thread
            if self.next_image_path:
                new_surf = self.load_image_surface(self.next_image_path)
                if new_surf:
                    self.current_image = new_surf
                    self.status_text = None
                self.next_image_path = None

            # Draw
            self.screen.fill(BLACK)

            if self.scheduler.night_mode_active:
                # Screen is "off", draw nothing (black)
                pass
            elif self.current_image:
                # Center image
                rect = self.current_image.get_rect(center=(self.screen_width//2, self.screen_height//2))
                self.screen.blit(self.current_image, rect)
            elif self.status_text:
                text_surf = self.font.render(self.status_text, True, WHITE)
                rect = text_surf.get_rect(center=(self.screen_width//2, self.screen_height//2))
                self.screen.blit(text_surf, rect)

            pygame.display.flip()
            self.clock.tick(10) # 10 FPS is enough for a static frame

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Check for display environment variable for headless run (optional)
    if not os.environ.get('DISPLAY'):
        os.environ['DISPLAY'] = ':0'

    app = PhotoFrameApp()
    app.run()
