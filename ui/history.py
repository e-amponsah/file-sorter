import csv
import os
import platform
import subprocess

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from logger import clear_event_log, get_event_log
from platform_utils import get_config_dir


class HistoryTabWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.table = QTableWidget(0, 5, self)
        self.table.setHorizontalHeaderLabels(["Time", "Action", "Source File", "Destination", "Note"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0, 140)
        self.table.setColumnWidth(1, 80)
        self.table.setColumnWidth(2, 200)
        self.table.setColumnWidth(3, 200)
        self.table.horizontalHeader().setStretchLastSection(True)

        clear_btn = QPushButton("Clear History", self)
        export_btn = QPushButton("Export CSV", self)
        clear_btn.clicked.connect(self._clear_history)
        export_btn.clicked.connect(self._export_csv)

        button_row = QHBoxLayout()
        button_row.addWidget(clear_btn)
        button_row.addWidget(export_btn)
        button_row.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(button_row)

        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    def refresh(self):
        events = get_event_log()
        self.table.setRowCount(len(events))
        for row, event in enumerate(events):
            time_item = QTableWidgetItem(str(event.get("timestamp", "")))
            action = str(event.get("action", ""))
            action_item = QTableWidgetItem(action)
            src_item = QTableWidgetItem(str(event.get("src", "")))
            dest_item = QTableWidgetItem(str(event.get("dest", "")))
            note_item = QTableWidgetItem(str(event.get("reason", "")))

            if action == "moved":
                action_item.setForeground(QColor("#2e7d32"))
            elif action == "skipped":
                action_item.setForeground(QColor("#ff8f00"))
            elif action == "error":
                action_item.setForeground(QColor("#c62828"))

            for item in [time_item, action_item, src_item, dest_item, note_item]:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            self.table.setItem(row, 0, time_item)
            self.table.setItem(row, 1, action_item)
            self.table.setItem(row, 2, src_item)
            self.table.setItem(row, 3, dest_item)
            self.table.setItem(row, 4, note_item)

    def _clear_history(self):
        clear_event_log()
        self.refresh()

    def _export_csv(self):
        config_dir = get_config_dir()
        config_dir.mkdir(parents=True, exist_ok=True)
        csv_path = config_dir / "history.csv"

        events = get_event_log()
        with csv_path.open("w", encoding="utf-8", newline="") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=["timestamp", "action", "src", "dest", "reason"])
            writer.writeheader()
            writer.writerows(events)

        try:
            system_name = platform.system()
            if system_name == "Windows":
                os.startfile(str(csv_path))  # type: ignore[attr-defined]
            elif system_name == "Darwin":
                subprocess.run(["open", str(csv_path)], check=False)
            else:
                subprocess.run(["xdg-open", str(csv_path)], check=False)
        except Exception as exc:
            QMessageBox.warning(self, "Exported", f"History saved to {csv_path}\nCould not auto-open file: {exc}")
