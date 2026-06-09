from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, 
    QListWidgetItem, QFrame, QLabel, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QPoint, QTimer
from PySide6.QtGui import QColor
import requests
from config.settings import BACKEND_URL


class NotificationItemWidget(QFrame):
    """Widget personnalisé pour chaque ligne de notification (Style SaaS Premium)"""
    def __init__(self, text, is_read, parent=None):
        super().__init__(parent)
        self.setObjectName("NotificationItem")
        
        # Layout principal de la ligne
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        
        # Message de la notification
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', sans-serif;
                font-size: 13px;
                color: #18181B; /* Zinc 900 */
                line-height: 1.4;
            }
        """)
        layout.addWidget(self.label, 1) # Prend tout l'espace disponible
        
        # Pastille de statut si non lue
        if not is_read:
            self.unread_dot = QFrame()
            self.unread_dot.setFixedSize(8, 8)
            self.unread_dot.setStyleSheet("""
                QFrame {
                    background-color: #2563EB; /* Bleu électrique moderne */
                    border-radius: 4px;
                }
            """)
            layout.addWidget(self.unread_dot, 0, Qt.AlignVCenter)
            
        # Feuille de style pour l'élément (effet de survol)
        self.setStyleSheet("""
            QFrame#NotificationItem {
                background-color: transparent;
                border-bottom: 1px solid #F4F4F5; /* Zinc 100 */
            }
            QFrame#NotificationItem:hover {
                background-color: #FAFAFA; /* Zinc 50 */
            }
        """)


class NotificationPopup(QDialog):

    def __init__(self, user_id, parent=None, anchor_button=None):
        super().__init__(parent)

        self.user_id = user_id
        self.anchor_button = anchor_button
        self._last_data = [] # Pour éviter de rebuild si rien n'a changé

        # Configuration de la fenêtre transparente pour gérer l'ombre
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(320, 420)

        # Layout principal avec des marges pour laisser de la place à l'ombre
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # Conteneur principal (Le "Card")
        self.container = QFrame()
        self.container.setObjectName("Container")
        self.container.setStyleSheet("""
            QFrame#Container {
                background-color: #FFFFFF;
                border: 1px solid #E4E4E7; /* Zinc 200 */
                border-radius: 12px;
            }
        """)
        
        # Effet d'ombre portée subtile
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 35))
        shadow.setOffset(0, 4)
        self.container.setGraphicsEffect(shadow)
        
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 8, 0, 8)
        container_layout.setSpacing(0)

        # Header du Popup
        header_label = QLabel("Notifications")
        header_label.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', sans-serif;
                font-weight: 600;
                font-size: 14px;
                color: #09090B; /* Zinc 950 */
                padding: 10px 14px;
            }
        """)
        container_layout.addWidget(header_label)

        # Liste des notifications
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: transparent;
            }
            QListWidget::item {
                background-color: transparent;
                padding: 0px;
            }
            QListWidget::item:selected {
                background-color: transparent;
            }
        """)
        # Désactiver les barres de défilement moches, utiliser la molette de manière fluide
        self.list_widget.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        container_layout.addWidget(self.list_widget)

        main_layout.addWidget(self.container)

        # Chargement des données et Timer
        self.load_notifications()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_notifications)
        self.timer.start(5000)

        self.position_under_button()

    def position_under_button(self):
        if self.anchor_button:
            # On ajuste légèrement l'axe Y (-10) pour compenser la marge de l'ombre
            pos = self.anchor_button.mapToGlobal(QPoint(-20, self.anchor_button.height() - 5))
            self.move(pos)

    def load_notifications(self):
        try:
            url = f"{BACKEND_URL}/notifications/{self.user_id}"
            resp = requests.get(url)

            if resp.status_code != 200:
                return

            data = resp.json()
            
            # Si les données n'ont pas changé, on n'impacte pas l'UI inutilement
            if data == self._last_data:
                return
            self._last_data = data

            self.list_widget.clear()

            if not data:
                # Optionnel : Message si aucune notification
                empty_item = QListWidgetItem()
                empty_label = QLabel("Aucune notification pour le moment")
                empty_label.setAlignment(Qt.AlignCenter)
                empty_label.setStyleSheet("color: #71717A; font-size: 12px; padding: 40px 0;")
                empty_item.setSizeHint(empty_label.sizeHint())
                self.list_widget.addItem(empty_item)
                self.list_widget.setItemWidget(empty_item, empty_label)
                return

            for notif in data:
                text = notif.get("message", "")
                is_read = notif.get("is_read", False)

                # Création de la ligne personnalisée
                item = QListWidgetItem()
                custom_widget = NotificationItemWidget(text, is_read)
                
                # Ajustement de la taille de l'item en fonction du contenu textuel
                item.setSizeHint(custom_widget.sizeHint())
                
                self.list_widget.addItem(item)
                self.list_widget.setItemWidget(item, custom_widget)

        except Exception as e:
            print("Notification error:", e)