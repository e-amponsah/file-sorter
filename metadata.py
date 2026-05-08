from pathlib import Path

from logger import get_logger

PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".tiff", ".heic"}
MUSIC_EXTS = {".mp3", ".flac", ".ogg", ".m4a"}


def get_photo_subfolder(file_path: str):
    path = Path(file_path)
    if path.suffix.lower() not in PHOTO_EXTS:
        return None

    try:
        from PIL import Image

        with Image.open(file_path) as image:
            exif = image._getexif() or {}

        model = exif.get(272)
        if model:
            safe_model = str(model).strip().replace("/", "-").replace("\\", "-")
            if safe_model:
                return f"Camera/{safe_model}"

        gps_info = exif.get(34853)
        if gps_info:
            return "Geotagged"
    except Exception as exc:
        get_logger().warning(f"EXIF/mutagen error on {file_path}: {exc}")
        return None

    return None


def get_music_subfolder(file_path: str):
    path = Path(file_path)
    if path.suffix.lower() not in MUSIC_EXTS:
        return None

    try:
        import mutagen

        tags = mutagen.File(file_path)
        if not tags:
            return None

        artist = None
        album = None

        if "TPE1" in tags:
            artist_frame = tags.get("TPE1")
            if artist_frame:
                artist = str(getattr(artist_frame, "text", [artist_frame])[0]).strip()
        elif "artist" in tags:
            artist_value = tags.get("artist")
            if isinstance(artist_value, list):
                artist = str(artist_value[0]).strip() if artist_value else None
            else:
                artist = str(artist_value).strip()

        if "TALB" in tags:
            album_frame = tags.get("TALB")
            if album_frame:
                album = str(getattr(album_frame, "text", [album_frame])[0]).strip()
        elif "album" in tags:
            album_value = tags.get("album")
            if isinstance(album_value, list):
                album = str(album_value[0]).strip() if album_value else None
            else:
                album = str(album_value).strip()

        if artist and album:
            return f"{artist}/{album}"
        if artist:
            return f"{artist}/Unknown Album"
    except Exception as exc:
        get_logger().warning(f"EXIF/mutagen error on {file_path}: {exc}")
        return None

    return None
