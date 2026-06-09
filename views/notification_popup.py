from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer


class NotificationPopup(QWidget):
    def __init__(self, message: str):
        super().__init__()

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )

        self.setStyleSheet("""
            background-color: #2c2f33;
            color: white;
            border-radius: 10px;
            padding: 10px;
            font-size: 14px;
        """)

        layout = QVBoxLayout()

        label = QLabel(message)
        label.setWordWrap(True)

        layout.addWidget(label)
        self.setLayout(layout)

        self.adjustSize()

        # 📍 position bottom-right
        screen = self.screen().geometry()
        self.move(
            screen.width() - self.width() - 20,
            screen.height() - self.height() - 50
        )

        self.show()

        # ⏱ auto close après 4 secondes
        QTimer.singleShot(4000, self.close)