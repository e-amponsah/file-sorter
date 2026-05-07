import os
import shutil
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from plyer import notification

# --- DYNAMIC PATH CONFIGURATION ---
# This automatically finds the Downloads folder on any Windows PC
home_dir = os.path.expanduser("~")
WATCH_PATH = os.path.join(home_dir, "Downloads", "Telegram Desktop")

# Destination folders (These will be created inside WATCH_PATH if they don't exist)
DESTINATIONS = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"],
    "Videos": [".mp4", ".mkv", ".mov", ".avi", ".flv"],
    "Documents": [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx", ".csv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Executables": [".exe", ".msi"],
    "Music": [".mp3", ".wav", ".aac", ".flac"]
}


def log_message(message):
    """Logs activity to a local file (ignored by GitHub)"""
    with open("sorter_log.txt", "a") as f:
        f.write(f"{time.ctime()}: {message}\n")


class DownloadHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            self.sort_file(event.src_path)

    def sort_file(self, file_path):
        # Wait a moment for the download to actually finish/stabilize
        time.sleep(1)

        filename = os.path.basename(file_path)
        extension = os.path.splitext(filename)[1].lower()

        for folder, extensions in DESTINATIONS.items():
            if extension in extensions:
                dest_folder = os.path.join(WATCH_PATH, folder)

                # Create the category folder if it doesn't exist
                if not os.path.exists(dest_folder):
                    os.makedirs(dest_folder)

                try:
                    dest_path = os.path.join(dest_folder, filename)

                    # Handle duplicate filenames
                    if os.path.exists(dest_path):
                        base, ext = os.path.splitext(filename)
                        dest_path = os.path.join(dest_folder, f"{base}_{int(time.time())}{ext}")

                    shutil.move(file_path, dest_path)
                    log_message(f"MOVED: {filename} to {folder}")

                    notification.notify(
                        title="File Sorted!",
                        message=f"Moved {filename} to {folder}",
                        app_name="Telegram Sorter",
                        timeout=5
                    )
                except Exception as e:
                    log_message(f"ERROR: {filename} could not be moved. {e}")
                break


if __name__ == "__main__":
    if not os.path.exists(WATCH_PATH):
        os.makedirs(WATCH_PATH)

    event_handler = DownloadHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_PATH, recursive=False)

    log_message("Sorter Started Tracking: " + WATCH_PATH)
    observer.start()

    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()