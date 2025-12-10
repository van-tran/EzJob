import logging
from googleapiclient.discovery import build
import auth

class PhotosService:
    def __init__(self):
        self.creds = auth.authenticate()
        if not self.creds:
            raise Exception("Authentication failed. Check credentials.")
        self.service = build('photoslibrary', 'v1', credentials=self.creds, static_discovery=False)

    def list_albums(self, page_size=50):
        """Lists albums in the user's account."""
        albums = []
        next_page_token = None

        while True:
            results = self.service.albums().list(
                pageSize=page_size,
                pageToken=next_page_token
            ).execute()

            items = results.get('albums', [])
            albums.extend(items)

            next_page_token = results.get('nextPageToken')
            if not next_page_token:
                break

        return albums

    def get_media_items(self, album_id):
        """Fetches all media items from a specific album."""
        media_items = []
        next_page_token = None

        body = {
            'albumId': album_id,
            'pageSize': 100
        }

        while True:
            if next_page_token:
                body['pageToken'] = next_page_token

            results = self.service.mediaItems().search(body=body).execute()
            items = results.get('mediaItems', [])
            media_items.extend(items)

            next_page_token = results.get('nextPageToken')
            if not next_page_token:
                break

        return media_items

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    try:
        service = PhotosService()
        albums = service.list_albums()
        for album in albums:
            print(f"ID: {album['id']}, Title: {album.get('title')}, Items: {album.get('mediaItemsCount')}")
    except Exception as e:
        print(e)
