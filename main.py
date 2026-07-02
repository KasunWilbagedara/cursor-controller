import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSlider, QCheckBox, QSpinBox, QGroupBox,
    QMessageBox, QFrame, QGridLayout, QSystemTrayIcon, QMenu,
    QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtGui import QIcon, QPixmap, QImage, QPainter, QColor, QBrush

import config
import config_manager
from tracking_worker import TrackingWorker


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.settings = config_manager.load_settings()

        # Force tracking OFF at startup so the user explicitly presses Start
        config.ENABLE_TRACKING = False

        self.worker = None

        self.setWindowTitle("AirCursor — Hand Gesture Controller")
        self.resize(920, 580)
        self.setMinimumSize(800, 500)
        self._apply_style()

        self._build_ui()
        self._build_tray()

    # ------------------------------------------------------------------
    # Styling
    # ------------------------------------------------------------------
    def _apply_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #111115;
                color: #e4e6eb;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
            }
            QGroupBox {
                background-color: #1c1c22;
                border: 1px solid #2a2b32;
                border-radius: 10px;
                margin-top: 18px;
                font-weight: bold;
                color: #00d2ff;
                font-size: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 14px;
                padding: 0 6px;
            }
            QLabel { color: #a8aab0; }
            QPushButton {
                background-color: #252530;
                border: 1px solid #36374a;
                color: #ffffff;
                border-radius: 8px;
                padding: 9px 18px;
                font-weight: bold;
            }
            QPushButton:hover  { background-color: #2e2f3e; border-color: #00d2ff; }
            QPushButton:pressed{ background-color: #1e1e28; }
            QPushButton#startBtn {
                font-size: 15px;
                padding: 13px;
                background-color: #1a3a4a;
                border-color: #00d2ff;
            }
            QPushButton#startBtn:hover { background-color: #1e4558; }
            QPushButton#stopBtn {
                font-size: 15px;
                padding: 13px;
                background-color: #1a3d1a;
                border-color: #00e676;
                color: #00e676;
            }
            QPushButton#stopBtn:hover { background-color: #1f4d1f; }
            QSlider::groove:horizontal {
                height: 5px;
                background: #2a2b32;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #00d2ff;
                width: 14px; height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
            QSlider::sub-page:horizontal { background: #00d2ff; border-radius: 3px; }
            QSpinBox {
                background-color: #252530;
                border: 1px solid #36374a;
                border-radius: 5px;
                padding: 4px 6px;
                color: #ffffff;
                min-width: 55px;
            }
            QCheckBox::indicator {
                width: 18px; height: 18px;
                border: 1px solid #36374a;
                border-radius: 4px;
                background: #252530;
            }
            QCheckBox::indicator:checked {
                background: #00d2ff;
                border-color: #00d2ff;
            }
            QFrame#previewFrame {
                background-color: #17171c;
                border: 1px solid #2a2b32;
                border-radius: 10px;
            }
        """)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.setSpacing(16)

        # ---- Left panel ----
        left = QWidget()
        left.setFixedWidth(360)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(12)

        # Title row
        title_row = QHBoxLayout()
        title = QLabel("AirCursor Controller")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #ffffff;")
        self._dot = QFrame()
        self._dot.setFixedSize(12, 12)
        self._dot.setStyleSheet("background:#ff1744; border-radius:6px;")
        title_row.addWidget(title)
        title_row.addStretch()
        title_row.addWidget(self._dot)
        lv.addLayout(title_row)

        # Status label
        self._status = QLabel("Status: Ready")
        self._status.setStyleSheet("color:#71767c; font-size:12px; margin-bottom:2px;")
        self._status.setWordWrap(True)
        lv.addWidget(self._status)

        # Toggle button
        self._toggle_btn = QPushButton("▶  Start Mouse Controller")
        self._toggle_btn.setObjectName("startBtn")
        self._toggle_btn.clicked.connect(self._toggle)
        lv.addWidget(self._toggle_btn)

        # Hardware group
        hw = QGroupBox("Hardware")
        hw_grid = QGridLayout(hw)
        hw_grid.setContentsMargins(12, 22, 12, 12)
        hw_grid.setSpacing(8)

        hw_grid.addWidget(QLabel("Webcam index:"), 0, 0)
        self._cam_spin = QSpinBox()
        self._cam_spin.setRange(0, 9)
        self._cam_spin.setValue(config.CAM_INDEX)
        self._cam_spin.valueChanged.connect(self._on_cam_index_change)
        hw_grid.addWidget(self._cam_spin, 0, 1)

        self._preview_chk = QCheckBox("Show live camera feed")
        self._preview_chk.setChecked(config.SHOW_PREVIEW)
        self._preview_chk.stateChanged.connect(self._on_preview_toggle)
        hw_grid.addWidget(self._preview_chk, 1, 0, 1, 2)

        lv.addWidget(hw)

        # Sensitivity group
        sens = QGroupBox("Sensitivity & Thresholds")
        sg = QGridLayout(sens)
        sg.setContentsMargins(12, 22, 12, 12)
        sg.setSpacing(8)

        self._smooth_sl,   self._smooth_lbl   = self._slider_row(sg, 0, "Cursor Smoothing:",    1,  20, int(config.SMOOTHING))
        self._acc_sl,      self._acc_lbl       = self._slider_row(sg, 1, "Cursor Speed:",        10, 50, int(config.ACCELERATION_MULTIPLIER * 10))
        self._click_sl,    self._click_lbl     = self._slider_row(sg, 2, "Click Pinch (px):",    15, 80, int(config.CLICK_THRESHOLD))
        self._conf_sl,     self._conf_lbl      = self._slider_row(sg, 3, "AI Confidence:",       10, 95, int(config.CONFIDENCE * 100))

        for sl in (self._smooth_sl, self._acc_sl, self._click_sl, self._conf_sl):
            sl.valueChanged.connect(self._on_slider_change)

        lv.addWidget(sens)

        # Save button
        save_btn = QPushButton("💾  Save Settings")
        save_btn.clicked.connect(self._save)
        lv.addWidget(save_btn)

        lv.addStretch()

        # ---- Right panel (preview) ----
        self._preview_frame = QFrame()
        self._preview_frame.setObjectName("previewFrame")
        pv = QVBoxLayout(self._preview_frame)
        pv.setContentsMargins(8, 8, 8, 8)

        self._preview_lbl = QLabel()
        self._preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._set_placeholder()
        pv.addWidget(self._preview_lbl)

        outer.addWidget(left)
        outer.addWidget(self._preview_frame, stretch=1)

    @staticmethod
    def _slider_row(grid, row, label, lo, hi, val):
        grid.addWidget(QLabel(label), row, 0)
        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setRange(lo, hi)
        sl.setValue(val)
        lbl = QLabel()
        grid.addWidget(sl, row, 1)
        grid.addWidget(lbl, row, 2)
        return sl, lbl

    def _update_slider_labels(self):
        self._smooth_lbl.setText(str(self._smooth_sl.value()))
        self._acc_lbl.setText(f"{self._acc_sl.value() / 10:.1f}×")
        self._click_lbl.setText(f"{self._click_sl.value()}px")
        self._conf_lbl.setText(f"{self._conf_sl.value() / 100:.2f}")

    # ------------------------------------------------------------------
    # Tray
    # ------------------------------------------------------------------
    def _build_tray(self):
        self._tray = QSystemTrayIcon(self._make_icon(), self)
        menu = QMenu()
        menu.addAction("Show Dashboard", self._show_window)
        self._tray_toggle = menu.addAction("Stop Tracking", self._toggle)
        menu.addSeparator()
        menu.addAction("Quit", self._quit)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._tray_activated)
        self._tray.show()

    def _make_icon(self):
        pm = QPixmap(32, 32)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QBrush(QColor("#1c1c22")))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, 28, 28)
        p.setBrush(QBrush(QColor("#00d2ff")))
        p.drawEllipse(8, 8, 16, 16)
        p.end()
        return QIcon(pm)

    # ------------------------------------------------------------------
    # Tracking start / stop
    # ------------------------------------------------------------------
    def _toggle(self):
        if self.worker and self.worker.isRunning():
            self._stop()
        else:
            self._start()

    def _start(self):
        if self.worker and self.worker.isRunning():
            return

        config.ENABLE_TRACKING = True
        self.worker = TrackingWorker()
        self.worker.frame_processed.connect(self._on_frame)
        self.worker.status_message.connect(self._on_status)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.start()

        self._toggle_btn.setText("⏹  Stop Mouse Controller")
        self._toggle_btn.setObjectName("stopBtn")
        self._toggle_btn.setStyle(self._toggle_btn.style())   # force stylesheet refresh
        self._dot.setStyleSheet("background:#00e676; border-radius:6px;")
        self._tray_toggle.setText("Stop Tracking")
        self._on_status("Initialising camera and AI model…")

    def _stop(self):
        config.ENABLE_TRACKING = False
        if self.worker:
            self.worker.stop()
            self.worker = None

        self._toggle_btn.setText("▶  Start Mouse Controller")
        self._toggle_btn.setObjectName("startBtn")
        self._toggle_btn.setStyle(self._toggle_btn.style())
        self._dot.setStyleSheet("background:#ff1744; border-radius:6px;")
        self._tray_toggle.setText("Start Tracking")
        self._set_placeholder()
        self._on_status("Stopped")

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    @pyqtSlot(QImage)
    def _on_frame(self, img: QImage):
        if not config.SHOW_PREVIEW:
            return
        pm = QPixmap.fromImage(img).scaled(
            self._preview_lbl.width(),
            self._preview_lbl.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self._preview_lbl.setPixmap(pm)

    @pyqtSlot(str)
    def _on_status(self, msg: str):
        self._status.setText(f"Status: {msg}")

    @pyqtSlot(str)
    def _on_error(self, err: str):
        self._stop()
        QMessageBox.critical(self, "Error", err)

    def _on_cam_index_change(self, v):
        config.CAM_INDEX = v
        # If currently running, restart with new camera
        if self.worker and self.worker.isRunning():
            self._stop()
            self._start()

    def _on_preview_toggle(self, state):
        config.SHOW_PREVIEW = bool(state)
        if not config.SHOW_PREVIEW:
            self._set_placeholder()

    def _on_slider_change(self):
        config.SMOOTHING                = float(self._smooth_sl.value())
        config.ACCELERATION_MULTIPLIER  = self._acc_sl.value() / 10.0
        config.CLICK_THRESHOLD          = float(self._click_sl.value())
        config.CONFIDENCE               = self._conf_sl.value() / 100.0
        self._update_slider_labels()

    def _set_placeholder(self):
        self._preview_lbl.clear()
        self._preview_lbl.setText(
            "📷  Camera feed will appear here\n\nPress  ▶ Start Mouse Controller"
        )
        self._preview_lbl.setStyleSheet(
            "color:#454550; font-size:14px; font-weight:bold;"
        )

    def _save(self):
        s = {
            "cam_index": config.CAM_INDEX,
            "smoothing": config.SMOOTHING,
            "acceleration_multiplier": config.ACCELERATION_MULTIPLIER,
            "click_threshold": config.CLICK_THRESHOLD,
            "confidence": config.CONFIDENCE,
            "show_preview": config.SHOW_PREVIEW,
            "enable_tracking": False,   # always start stopped
        }
        config_manager.save_settings(s)
        self._on_status("Settings saved ✓")

    # ------------------------------------------------------------------
    # Window / tray behaviour
    # ------------------------------------------------------------------
    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()

    def _show_window(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if self._tray.isVisible():
            self.hide()
            self._tray.showMessage(
                "AirCursor running in background",
                "Double-click the tray icon to open the dashboard.",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )
            event.ignore()
        else:
            self._stop()
            event.accept()

    def _quit(self):
        self._stop()
        QApplication.quit()


# ---------------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("AirCursor")
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow()
    w.show()
    # Update slider labels after window is constructed
    w._update_slider_labels()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()