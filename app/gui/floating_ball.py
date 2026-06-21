"""Floating ball widget for the GUI launcher."""
from __future__ import annotations

from PyQt5.QtCore import Qt, QPoint, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
)


class FloatingBall(QFrame):
    """Deepin 风格悬浮球实现（右下角常驻，支持拖拽与点击展开）。"""

    clicked = pyqtSignal()
    right_clicked = pyqtSignal(QPoint)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("floatingBall")
        self._drag_pos = QPoint()
        self._dragging = False
        self._drag_delta = 0

        self._init_ui()
        self._init_shadow()
        self._init_animation()

    def _init_ui(self) -> None:
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(56, 56)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        self.icon_label = QLabel("🤖")
        self.icon_label.setObjectName("ballIcon")
        self.icon_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(22)
        self.icon_label.setFont(font)
        layout.addWidget(self.icon_label)

        self.setStyleSheet(
            """
            QFrame#floatingBall {
                background-color: #0172ff;
                border-radius: 28px;
                border: none;
            }
            QFrame#floatingBall:hover {
                background-color: #1f80ff;
            }
            QLabel#ballIcon {
                color: white;
                background: transparent;
            }
            """
        )

        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 80, screen.height() - 200)

    def _init_shadow(self) -> None:
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 80))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

    def _init_animation(self) -> None:
        self._pos_animation = QPropertyAnimation(self, b"pos")
        self._pos_animation.setDuration(200)
        self._pos_animation.setEasingCurve(QEasingCurve.OutCubic)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.pos()
            self._dragging = False
            self._drag_delta = 0
            event.accept()
        elif event.button() == Qt.RightButton:
            self.right_clicked.emit(event.globalPos())
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.LeftButton:
            new_pos = event.globalPos() - self._drag_pos
            self.move(new_pos)
            self._dragging = True
            self._drag_delta += 1
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            if not self._dragging:
                self.clicked.emit()
            else:
                if self._drag_delta < 5:
                    self._dragging = False
                    self.clicked.emit()
                else:
                    self._snap_to_edge()
            self._drag_delta = 0
            event.accept()

    def _snap_to_edge(self) -> None:
        screen = QApplication.primaryScreen().geometry()
        ball_pos = self.pos()
        center_x = ball_pos.x() + self.width() // 2
        if center_x < screen.width() // 2:
            target_x = screen.left() + 10
        else:
            target_x = screen.right() - self.width() - 10
        target_y = max(screen.top() + 10, min(ball_pos.y(), screen.bottom() - self.height() - 10))
        self._pos_animation.setStartValue(ball_pos)
        self._pos_animation.setEndValue(QPoint(target_x, target_y))
        self._pos_animation.start()

    def enterEvent(self, event) -> None:
        self.setFixedSize(60, 60)
        event.accept()

    def leaveEvent(self, event) -> None:
        self.setFixedSize(56, 56)
        event.accept()

    def set_status(self, status: str) -> None:
        icon = {
            "idle": "🤖",
            "working": "⏳",
            "success": "✅",
            "error": "⚠️",
        }
        self.icon_label.setText(icon.get(status, "🤖"))
