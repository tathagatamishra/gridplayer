"""Auto-hide the Windows caption while keeping the native resizing frame."""

from time import monotonic

from PyQt5.QtCore import QObject, Qt, QTimer
from PyQt5.QtGui import QCursor
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QToolButton, QWidget

from gridplayer.settings import Settings
from gridplayer.utils.win32_window import set_caption_visible


class AutoTitleBar(QObject):
    def __init__(self, window, restore=None, quit_player=None):
        super().__init__(window)
        self._controls = QWidget(
            window, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
        )
        self._controls.setAttribute(Qt.WA_ShowWithoutActivating)
        self._controls.setStyleSheet("""
            QWidget { background: #232323; color: white; }
            QToolButton { border: none; font: 14px 'Segoe MDL2 Assets'; }
            QToolButton:hover { background: #484848; }
            QToolButton#closePlayer:hover { background: #c42b1c; }
        """)
        layout = QHBoxLayout(self._controls)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        for glyph, label, callback in (
            ("\ue921", "Minimize", window.showMinimized),
            ("\ue923", "Exit fullscreen", restore or window.showNormal),
            ("\ue8bb", "Close", quit_player or window.close),
        ):
            button = QToolButton(self._controls)
            button.setText(glyph)
            button.setAccessibleName(label)
            button.setToolTip(label)
            button.setFixedSize(46, 34)
            button.setFocusPolicy(Qt.NoFocus)
            if label == "Close":
                button.setObjectName("closePlayer")
            button.clicked.connect(self._controls.hide)
            button.clicked.connect(callback)
            layout.addWidget(button)
        self._controls.setFixedSize(138, 34)
        self._visible = True
        self._last_activity = monotonic()
        self._last_position = None
        self._enabled = False
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self.update_caption)
        self._timer.start()

    def update_caption(self):
        window = self.parent()
        now = monotonic()
        enabled = Settings().get("player/hide_title_bar")
        if enabled != self._enabled:
            self._enabled = enabled
            self._last_activity = now
        if window.isVisible() and not window.isMinimized() and window.isFullScreen():
            self._update_fullscreen(window, now)
            return
        self._controls.hide()
        if not window.isVisible() or window.isMinimized():
            self._last_activity = now
            return
        if not enabled:
            if not self._visible:
                self._set_visible(True)
            return

        self._set_visible(self._visible)
        position = QCursor.pos()
        frame = window.frameGeometry()
        inside = frame.contains(position)
        # Keep the caption available while its buttons or drag area are in use.
        caption_bottom = window.mapToGlobal(window.rect().topLeft()).y()
        on_caption = inside and position.y() < caption_bottom
        at_top = inside and position.y() < frame.top() + 8
        busy = (
            QApplication.mouseButtons() != Qt.NoButton
            or QApplication.activePopupWidget() is not None
            or QApplication.activeModalWidget() is not None
        )
        moved = position != self._last_position
        self._last_position = position
        if busy or on_caption or (self._visible and inside and moved):
            self._last_activity = now
        if not self._visible and at_top and not busy:
            self._set_visible(True)
            self._last_activity = now
        elif self._visible and not busy and not on_caption:
            timeout = max(1, min(60, Settings().get("player/title_bar_timeout")))
            if now - self._last_activity >= timeout:
                self._set_visible(False)

    def _update_fullscreen(self, window, now):
        controls = self._controls
        frame = window.frameGeometry()
        pos = QCursor.pos()
        if (
            not window.isActiveWindow()
            or QApplication.activePopupWidget()
            or QApplication.activeModalWidget()
        ):
            controls.hide()
            return
        controls.move(frame.right() + 1 - controls.width(), frame.top())
        near_top = frame.contains(pos) and pos.y() < frame.top() + 12
        if near_top and not QApplication.mouseButtons():
            if not controls.isVisible():
                controls.show()
                controls.raise_()
        if near_top or controls.geometry().contains(pos) or QApplication.mouseButtons():
            self._last_activity = now
        elif now - self._last_activity >= max(
            1, min(60, Settings().get("player/title_bar_timeout"))
        ):
            controls.hide()

    def _set_visible(self, visible):
        # Query/apply the native style even when our state is unchanged: Qt can
        # restore frame styles on leaving fullscreen or changing window flags.
        if set_caption_visible(self.parent(), visible):
            self._visible = visible
