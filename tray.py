import threading
from pathlib import Path


def _ensure_icon():
    from PIL import Image, ImageDraw, ImageFont

    icon_path = Path.home() / ".filesorter" / "tray_icon.png"
    icon_path.parent.mkdir(parents=True, exist_ok=True)

    if icon_path.exists():
        return Image.open(icon_path)

    size = 32
    image = Image.new("RGBA", (size, size), (43, 120, 231, 255))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    text = "S"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    draw.text(((size - text_w) / 2, (size - text_h) / 2 - 1), text, fill=(255, 255, 255, 255), font=font)
    image.save(icon_path)
    return image


class TrayController:
    def __init__(self, app_controller):
        self._app = app_controller
        self._icon = None
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="tray-thread", daemon=True)
        self._thread.start()

    def _run(self):
        import pystray

        image = _ensure_icon()

        def toggle_pause(_icon, _item):
            self._app.toggle_pause()
            if self._icon:
                self._icon.update_menu()

        def open_settings(_icon, _item):
            self._app.open_settings()

        def open_history(_icon, _item):
            self._app.open_history()

        def quit_app(_icon, _item):
            self._app.quit()
            _icon.stop()

        menu = pystray.Menu(
            pystray.MenuItem(
                lambda _item: "Resume Monitoring" if self._app.is_paused else "Pause Monitoring",
                toggle_pause,
            ),
            pystray.MenuItem("Open Settings", open_settings),
            pystray.MenuItem("View Recent Activity", open_history),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", quit_app),
        )

        self._icon = pystray.Icon("file-sorter", image, "File Sorter", menu)
        self._icon.run()

    def stop(self):
        if self._icon:
            self._icon.stop()
