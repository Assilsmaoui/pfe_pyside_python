from views.app_entry import LoginWindow
from PySide6.QtWidgets import QApplication


#     # Ferme la fenêtre principale et ouvre la page login sans recréer QApplication
# def relaunch_app():
#     from views.app_entry import LoginWindow
#     login = LoginWindow()
#     login.show()
#     return login
# utils/relaunch.py

_login_window_instance = None

def relaunch_app():
    global _login_window_instance
    from views.app_entry import LoginWindow

    _login_window_instance = LoginWindow()
    _login_window_instance.show()

    return _login_window_instance
