import os
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow

from views.login_view import LoginViewQt
from views.main_windowwww import MainWindowQt


ICON_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logo.ico"))

class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Connexion utilisateur")
        self.resize(400, 300)
        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))
        self.login_view = LoginViewQt(on_success=self.handle_login_success)
        self.setCentralWidget(self.login_view)
    def handle_login_success(self, result):
        self.main_window = MainWindowQt()
        if os.path.exists(ICON_PATH):
            self.main_window.setWindowIcon(QIcon(ICON_PATH))
        self.main_window.handle_login_success(result)
        self.main_window.show()
        self.close()
    def show_login(self):
        self.login_view = LoginViewQt(on_success=self.handle_login_success)
        self.setCentralWidget(self.login_view)
        self.show()

    # def handle_login_success(self, result):
    #     self.main_window = MainWindowQt()
    #     self.main_window.token = result.get('token')
    #     self.main_window.username = result.get('username')
    #     self.main_window.handle_login_success(result)
    #     self.main_window.show()
    #     self.close()

def run_app():
    app = QApplication(sys.argv)
    if os.path.exists(ICON_PATH):
        app.setWindowIcon(QIcon(ICON_PATH))
    login_window = LoginWindow()
    login_window.show()
    sys.exit(app.exec())
