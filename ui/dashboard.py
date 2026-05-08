import os
import platform
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from ui.history import HistoryTabWidget


class DashboardWindow(QDialog):
    COMMON_EXTENSIONS = [
        ".pdf",
        ".docx",
        ".xlsx",
        ".pptx",
        ".txt",
        ".csv",
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".mp4",
        ".mov",
        ".mp3",
        ".wav",
        ".zip",
    ]

    def __init__(
        self,
        config_data,
        on_sources_changed,
        on_rules_saved,
        on_startup_changed,
        on_optional_settings_changed,
        app_command,
        parent=None,
    ):
        super().__init__(parent)
        self._config = config_data
        self._on_sources_changed = on_sources_changed
        self._on_rules_saved = on_rules_saved
        self._on_startup_changed = on_startup_changed
        self._on_optional_settings_changed = on_optional_settings_changed
        self._app_command = app_command

        self.setWindowTitle("File Sorter — Settings")
        self.setFixedSize(680, 520)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowMaximizeButtonHint)

        self.tabs = QTabWidget(self)
        self._build_sources_tab()
        self._build_rules_tab()
        self._build_startup_tab()
        self._build_history_tab()

        root = QVBoxLayout(self)
        root.addWidget(self.tabs)

    def _build_sources_tab(self):
        tab = QWidget(self)
        layout = QVBoxLayout(tab)

        self.sources_list = QListWidget(tab)
        for source in self._config.get("sources", []):
            self.sources_list.addItem(source)

        button_row = QHBoxLayout()
        add_btn = QPushButton("Add Folder", tab)
        remove_btn = QPushButton("Remove", tab)
        add_btn.clicked.connect(self._add_source_folder)
        remove_btn.clicked.connect(self._remove_source_folder)
        button_row.addWidget(add_btn)
        button_row.addWidget(remove_btn)
        button_row.addStretch()

        layout.addWidget(self.sources_list)
        layout.addLayout(button_row)

        self.tabs.addTab(tab, "Sources")

    def _build_rules_tab(self):
        tab = QWidget(self)
        layout = QVBoxLayout(tab)

        self.rules_table = QTableWidget(0, 5, tab)
        self.rules_table.setHorizontalHeaderLabels(
            ["Extension", "Destination Folder", "Date Subfolders", "Metadata Sorting", "Duplicate Action"]
        )
        self.rules_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.rules_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        header = self.rules_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        for rule in self._config.get("rules", []):
            self._append_rule_row(rule)

        button_row = QHBoxLayout()
        add_rule_btn = QPushButton("Add Rule", tab)
        remove_rule_btn = QPushButton("Remove Rule", tab)
        save_rules_btn = QPushButton("Save", tab)
        add_rule_btn.clicked.connect(lambda: self._append_rule_row({}))
        remove_rule_btn.clicked.connect(self._remove_selected_rule)
        save_rules_btn.clicked.connect(self._save_rules)

        button_row.addWidget(add_rule_btn)
        button_row.addWidget(remove_rule_btn)
        button_row.addStretch()
        button_row.addWidget(save_rules_btn)

        layout.addWidget(self.rules_table)
        layout.addLayout(button_row)
        self.tabs.addTab(tab, "Rules")

    def _build_startup_tab(self):
        tab = QWidget(self)
        layout = QVBoxLayout(tab)

        self.startup_checkbox = QCheckBox("Launch at system startup", tab)
        self.startup_checkbox.setChecked(bool(self._config.get("run_at_startup", False)))
        self.startup_checkbox.stateChanged.connect(self._handle_startup_toggle)

        optional_box = QGroupBox("Optional Automation", tab)
        optional_layout = QFormLayout(optional_box)
        self.auto_unzip_checkbox = QCheckBox("Enable auto-unzip (.zip/.rar)", optional_box)
        self.auto_unzip_checkbox.setChecked(bool(self._config.get("auto_unzip", False)))

        self.cleanup_enabled_checkbox = QCheckBox("Enable daily cleanup scheduler", optional_box)
        self.cleanup_enabled_checkbox.setChecked(bool(self._config.get("cleanup_enabled", False)))

        self.cleanup_folders_text = QTextEdit(optional_box)
        self.cleanup_folders_text.setPlaceholderText("One folder path per line")
        self.cleanup_folders_text.setPlainText("\n".join(self._config.get("cleanup_folders", [])))
        self.cleanup_folders_text.setFixedHeight(90)

        self.cleanup_days_spin = QSpinBox(optional_box)
        self.cleanup_days_spin.setRange(1, 365)
        self.cleanup_days_spin.setValue(int(self._config.get("cleanup_days", 30)))

        save_optional_btn = QPushButton("Save Optional Features", optional_box)
        save_optional_btn.clicked.connect(self._save_optional_settings)

        optional_layout.addRow(self.auto_unzip_checkbox)
        optional_layout.addRow(self.cleanup_enabled_checkbox)
        optional_layout.addRow(QLabel("Cleanup folders:"), self.cleanup_folders_text)
        optional_layout.addRow(QLabel("Cleanup days:"), self.cleanup_days_spin)
        optional_layout.addRow(save_optional_btn)

        layout.addWidget(self.startup_checkbox)
        layout.addWidget(optional_box)
        layout.addStretch()
        self.tabs.addTab(tab, "Startup")

    def _build_history_tab(self):
        self.history_tab = HistoryTabWidget(self)
        self.tabs.addTab(self.history_tab, "History")

    def open_history_tab(self):
        history_index = self.tabs.indexOf(self.history_tab)
        if history_index >= 0:
            self.tabs.setCurrentIndex(history_index)
            self.history_tab.refresh()

    def _add_source_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose Folder to Monitor")
        if not folder:
            return

        existing = [self.sources_list.item(i).text() for i in range(self.sources_list.count())]
        if folder in existing:
            return

        self.sources_list.addItem(folder)
        self._sync_sources()

    def _remove_source_folder(self):
        row = self.sources_list.currentRow()
        if row < 0:
            return
        self.sources_list.takeItem(row)
        self._sync_sources()

    def _sync_sources(self):
        sources = [self.sources_list.item(i).text() for i in range(self.sources_list.count())]
        self._config["sources"] = sources
        self._on_sources_changed(sources)

    def _append_rule_row(self, rule: dict):
        row = self.rules_table.rowCount()
        self.rules_table.insertRow(row)

        ext_combo = QComboBox(self.rules_table)
        ext_combo.setEditable(True)
        ext_combo.addItems(self.COMMON_EXTENSIONS)
        ext_value = str(rule.get("ext", "")).strip().lower()
        if ext_value and not ext_value.startswith("."):
            ext_value = f".{ext_value}"
        if ext_value:
            ext_combo.setCurrentText(ext_value)

        dest_widget = QWidget(self.rules_table)
        dest_layout = QHBoxLayout(dest_widget)
        dest_layout.setContentsMargins(0, 0, 0, 0)
        dest_layout.setSpacing(6)
        dest_edit = QLineEdit(str(rule.get("dest", "")), dest_widget)
        dest_edit.setPlaceholderText("Select destination folder")
        browse_btn = QPushButton("Browse...", dest_widget)
        browse_btn.clicked.connect(lambda _checked=False, edit=dest_edit: self._browse_destination_into(edit))
        dest_layout.addWidget(dest_edit)
        dest_layout.addWidget(browse_btn)

        date_item = QTableWidgetItem("")
        date_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable)
        date_item.setCheckState(
            Qt.CheckState.Checked if bool(rule.get("date_subfolders", False)) else Qt.CheckState.Unchecked
        )
        metadata_item = QTableWidgetItem("")
        metadata_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable)
        metadata_item.setCheckState(
            Qt.CheckState.Checked if bool(rule.get("metadata_sorting", False)) else Qt.CheckState.Unchecked
        )
        dup_combo = QComboBox(self.rules_table)
        dup_combo.addItems(["Skip", "Rename", "Overwrite"])
        dup_value = str(rule.get("on_duplicate", "rename")).strip().lower()
        if dup_value == "skip":
            dup_combo.setCurrentText("Skip")
        elif dup_value == "overwrite":
            dup_combo.setCurrentText("Overwrite")
        else:
            dup_combo.setCurrentText("Rename")

        self.rules_table.setCellWidget(row, 0, ext_combo)
        self.rules_table.setCellWidget(row, 1, dest_widget)
        self.rules_table.setItem(row, 2, date_item)
        self.rules_table.setItem(row, 3, metadata_item)
        self.rules_table.setCellWidget(row, 4, dup_combo)

    def _browse_destination_into(self, line_edit: QLineEdit):
        folder = QFileDialog.getExistingDirectory(self, "Choose Destination Folder")
        if folder:
            line_edit.setText(folder)

    def _remove_selected_rule(self):
        row = self.rules_table.currentRow()
        if row >= 0:
            self.rules_table.removeRow(row)

    def _save_rules(self):
        rules = []
        for row in range(self.rules_table.rowCount()):
            ext_widget = self.rules_table.cellWidget(row, 0)
            dest_widget = self.rules_table.cellWidget(row, 1)
            date_item = self.rules_table.item(row, 2)
            metadata_item = self.rules_table.item(row, 3)
            dup_widget = self.rules_table.cellWidget(row, 4)

            ext = (ext_widget.currentText() if isinstance(ext_widget, QComboBox) else "").strip().lower()
            if ext and not ext.startswith("."):
                ext = f".{ext}"

            dest = ""
            if isinstance(dest_widget, QWidget):
                dest_edit = dest_widget.findChild(QLineEdit)
                if dest_edit:
                    dest = dest_edit.text().strip()
            if not ext or not dest:
                continue

            on_duplicate = "rename"
            if isinstance(dup_widget, QComboBox):
                on_duplicate = dup_widget.currentText().strip().lower()
            if on_duplicate not in {"skip", "rename", "overwrite"}:
                on_duplicate = "rename"

            rules.append(
                {
                    "ext": ext,
                    "dest": dest,
                    "date_subfolders": bool(date_item and date_item.checkState() == Qt.CheckState.Checked),
                    "metadata_sorting": bool(metadata_item and metadata_item.checkState() == Qt.CheckState.Checked),
                    "on_duplicate": on_duplicate,
                }
            )

        self._config["rules"] = rules
        self._on_rules_saved(rules)
        QMessageBox.information(self, "Saved", "Rules have been saved.")

    def _save_optional_settings(self):
        cleanup_folders = [
            line.strip()
            for line in self.cleanup_folders_text.toPlainText().splitlines()
            if line.strip()
        ]
        optional_settings = {
            "auto_unzip": self.auto_unzip_checkbox.isChecked(),
            "cleanup_enabled": self.cleanup_enabled_checkbox.isChecked(),
            "cleanup_folders": cleanup_folders,
            "cleanup_days": self.cleanup_days_spin.value(),
        }
        self._config.update(optional_settings)
        self._on_optional_settings_changed(optional_settings)
        QMessageBox.information(self, "Saved", "Optional automation settings have been saved.")

    def _handle_startup_toggle(self, state):
        enabled = state == Qt.CheckState.Checked.value
        try:
            self._set_startup_enabled(enabled)
            self._config["run_at_startup"] = enabled
            self._on_startup_changed(enabled)
        except RuntimeError as exc:
            self.startup_checkbox.blockSignals(True)
            self.startup_checkbox.setChecked(not enabled)
            self.startup_checkbox.blockSignals(False)
            QMessageBox.critical(self, "Startup Error", str(exc))

    def _set_startup_enabled(self, enabled: bool):
        system_name = platform.system()
        app_name = "FileSorter"
        command = self._app_command

        if system_name == "Windows":
            self._set_startup_windows(app_name, command, enabled)
            return

        if system_name == "Darwin":
            self._set_startup_macos(app_name, command, enabled)
            return

        if system_name == "Linux":
            self._set_startup_linux(app_name, command, enabled)
            return

        raise RuntimeError(f"Unsupported platform for startup option: {system_name}")

    def _set_startup_windows(self, app_name: str, command: str, enabled: bool):
        try:
            import winreg  # type: ignore[attr-defined]

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                if enabled:
                    winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, command)
                else:
                    try:
                        winreg.DeleteValue(key, app_name)
                    except FileNotFoundError:
                        pass
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"Failed to update Windows startup entry: {exc}") from exc

    def _set_startup_macos(self, app_name: str, command: str, enabled: bool):
        try:
            launch_agents = Path.home() / "Library" / "LaunchAgents"
            plist_path = launch_agents / f"com.local.{app_name.lower()}.plist"
            launch_agents.mkdir(parents=True, exist_ok=True)

            if enabled:
                plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
  <dict>
    <key>Label</key><string>com.local.{app_name.lower()}</string>
    <key>ProgramArguments</key>
    <array><string>/bin/sh</string><string>-c</string><string>{command}</string></array>
    <key>RunAtLoad</key><true/>
  </dict>
</plist>
"""
                plist_path.write_text(plist, encoding="utf-8")
            elif plist_path.exists():
                plist_path.unlink()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"Failed to update macOS startup entry: {exc}") from exc

    def _set_startup_linux(self, app_name: str, command: str, enabled: bool):
        try:
            autostart_dir = Path.home() / ".config" / "autostart"
            desktop_path = autostart_dir / f"{app_name.lower()}.desktop"
            autostart_dir.mkdir(parents=True, exist_ok=True)

            if enabled:
                desktop_content = (
                    "[Desktop Entry]\n"
                    "Type=Application\n"
                    f"Name={app_name}\n"
                    f"Exec={command}\n"
                    "X-GNOME-Autostart-enabled=true\n"
                )
                desktop_path.write_text(desktop_content, encoding="utf-8")
                os.chmod(desktop_path, 0o755)
            elif desktop_path.exists():
                desktop_path.unlink()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"Failed to update Linux startup entry: {exc}") from exc


def default_app_command() -> str:
    executable = sys.executable
    script = Path(sys.argv[0]).resolve()
    return f'"{executable}" "{script}"'
