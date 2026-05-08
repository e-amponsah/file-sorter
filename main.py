import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from config import load_config, save_config
from logger import add_event, get_logger
from scheduler import CleanupScheduler
from sorter import move_file
from tray import TrayController
from ui.dashboard import DashboardWindow, default_app_command
from unzipper import handle_archive


class UiBridge(QObject):
    open_settings_requested = pyqtSignal()
    open_history_requested = pyqtSignal()
    quit_requested = pyqtSignal()


class SortingEventHandler(FileSystemEventHandler):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller

    def on_created(self, event):
        if not event.is_directory:
            self.controller.sort_file(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.controller.sort_file(event.dest_path)


class AppController:
    def __init__(self, qt_app: QApplication):
        self.logger = get_logger()
        self.qt_app = qt_app
        self.config = load_config()
        self.is_paused = False
        self.observer = None
        self.dashboard = None
        self.cleanup_scheduler = CleanupScheduler(self.get_config_snapshot, self.add_activity)

        self.bridge = UiBridge()
        self.bridge.open_settings_requested.connect(self._open_settings_impl)
        self.bridge.open_history_requested.connect(self._open_history_impl)
        self.bridge.quit_requested.connect(self._quit_impl)

    def start(self):
        self.start_observer(self.config.get("sources", []))
        if bool(self.config.get("cleanup_enabled", False)):
            self.cleanup_scheduler.start()

    def add_activity(self, text: str):
        self.logger.info(text)
        add_event(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "info", "", "", text)

    def sort_file(self, file_path: str):
        if self.is_paused:
            return

        try:
            result = move_file(file_path, self.config)
            if result:
                message = result.get("message", "File processed")
                action = result.get("action", "")
                src = result.get("src", file_path)
                dest = result.get("dest_path", "")
                note = result.get("reason", "")

                if action == "moved":
                    self.logger.info(f"Moved: {src} → {dest}")
                    add_event(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "moved", src, dest, "")
                elif action == "skipped":
                    self.logger.info(f"Skipped duplicate: {src}")
                    add_event(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "skipped", src, dest, note or message)
                else:
                    self.add_activity(message)

                moved_path = result.get("dest_path")
                ext = Path(moved_path).suffix.lower() if moved_path else ""
                if bool(self.config.get("auto_unzip", False)) and ext in {".zip", ".rar"}:
                    archive_msg = handle_archive(moved_path, self.config)
                    if archive_msg:
                        self.add_activity(archive_msg)
        except TimeoutError:
            self.logger.warning(f"Skipped (file in use): {file_path}")
            add_event(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "skipped", file_path, "", "file in use")
        except Exception as exc:  # noqa: BLE001
            self.logger.error(f"Unexpected handler error for {file_path}: {exc}\n{traceback.format_exc()}")
            add_event(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "error", file_path, "", str(exc))

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        self.add_activity("Monitoring paused" if self.is_paused else "Monitoring resumed")

    def open_settings(self):
        self.bridge.open_settings_requested.emit()

    def open_history(self):
        self.bridge.open_history_requested.emit()

    def quit(self):
        self.bridge.quit_requested.emit()

    def _open_settings_impl(self):
        if self.dashboard is None:
            self.dashboard = DashboardWindow(
                self.config,
                on_sources_changed=self.update_sources,
                on_rules_saved=self.update_rules,
                on_startup_changed=self.update_startup,
                on_optional_settings_changed=self.update_optional_settings,
                app_command=default_app_command(),
            )
        self.dashboard.show()
        self.dashboard.raise_()
        self.dashboard.activateWindow()

    def _open_history_impl(self):
        self._open_settings_impl()
        self.dashboard.open_history_tab()

    def _quit_impl(self):
        self.cleanup_scheduler.stop()
        self.stop_observer()
        self.qt_app.quit()

    def update_sources(self, sources):
        self.config["sources"] = sources
        save_config(self.config)
        self.restart_observer()
        self.add_activity("Updated monitored source folders")

    def update_rules(self, rules):
        self.config["rules"] = rules
        save_config(self.config)
        self.restart_observer()
        self.add_activity("Updated sorting rules")

    def update_startup(self, enabled: bool):
        self.config["run_at_startup"] = bool(enabled)
        save_config(self.config)

    def update_optional_settings(self, settings: dict):
        self.config["auto_unzip"] = bool(settings.get("auto_unzip", False))
        self.config["cleanup_enabled"] = bool(settings.get("cleanup_enabled", False))
        self.config["cleanup_folders"] = list(settings.get("cleanup_folders", []))
        self.config["cleanup_days"] = int(settings.get("cleanup_days", 30))
        save_config(self.config)

        self.cleanup_scheduler.stop()
        if self.config["cleanup_enabled"]:
            self.cleanup_scheduler.start()
        self.add_activity("Updated optional automation settings")

    def get_config_snapshot(self):
        return dict(self.config)

    def restart_observer(self):
        self.stop_observer()
        self.start_observer(self.config.get("sources", []))

    def start_observer(self, sources):
        valid_sources = [src for src in sources if src and os.path.isdir(src)]
        if not valid_sources:
            self.add_activity("No valid source folders configured")
            self.observer = None
            return

        event_handler = SortingEventHandler(self)
        self.observer = Observer()
        for src in valid_sources:
            self.observer.schedule(event_handler, src, recursive=False)

        self.observer.start()
        self.add_activity(f"Monitoring {len(valid_sources)} source folder(s)")

    def stop_observer(self):
        if self.observer is None:
            return
        self.observer.stop()
        self.observer.join(timeout=3)
        self.observer = None


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    controller = AppController(app)
    controller.start()
    controller.open_settings()

    tray = TrayController(controller)
    tray.start()

    exit_code = app.exec()
    controller.cleanup_scheduler.stop()
    tray.stop()
    controller.stop_observer()
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
