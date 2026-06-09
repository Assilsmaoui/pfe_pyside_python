import requests
from datetime import datetime

from config.settings import BACKEND_URL

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)


class UserTasksViewQt(QWidget):

    def __init__(self, user_id,token, on_task_started=None, on_task_stopped=None, parent=None):
        super().__init__(parent)

        self.user_id = user_id
        self.token = token   # 🔥 AJOUT ICI
        #self.logout_callback = logout_callback
        self.on_task_started = on_task_started
        self.on_task_stopped = on_task_stopped
        self._is_syncing_overdue = False

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.apply_styles()
        self.init_ui()
        self.logger_process = None   # ✅ AJOUT ICI (UNE SEULE LIGNE)


    # ================= STYLE =================
    def apply_styles(self):
        self.setStyleSheet("""
            QWidget { background-color: transparent; font-family: 'Inter', 'Segoe UI', sans-serif; }

            QFrame#MainCard {
                background-color: #FFFFFF;
                border-radius: 20px;
                border: 1px solid #E5E7EB;
            }

            QLabel#TitleLabel {
                font-size: 24px;
                font-weight: 800;
                color: #1F2937;
            }

            QTableWidget {
                background-color: transparent;
                border: none;
                gridline-color: #F3F4F6;
                font-size: 13px;
                color: #4B5563;
            }

            QHeaderView::section {
                background-color: #F9FAFB;
                padding: 15px;
                border: none;
                font-weight: 700;
                color: #9CA3AF;
                font-size: 11px;
            }

            QPushButton#StartBtn {
                background-color: #DBEAFE;
                color: #1E40AF;
                border-radius: 6px;
                font-weight: bold;
                border: none;
                font-size: 11px;
                padding: 5px 12px;
            }

            QPushButton#FinishBtn {
                background-color: #D1FAE5;
                color: #065F46;
                border-radius: 6px;
                font-weight: bold;
                border: none;
                font-size: 11px;
                padding: 5px 12px;
            }

            QPushButton#PrimaryAction {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #4B5563, stop:1 #1F2937);
                color: white;
                border-radius: 10px;
                padding: 12px 24px;
                font-weight: bold;
            }
        """)

    # ================= UI =================
    def init_ui(self):
        self.main_card = QFrame()
        self.main_card.setObjectName("MainCard")

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 15))
        shadow.setYOffset(10)
        self.main_card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self.main_card)
        layout.setContentsMargins(35, 35, 35, 35)

        header = QHBoxLayout()
        title = QLabel("Tableau des Tâches")
        title.setObjectName("TitleLabel")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["TITRE", "DESCRIPTION", "PRIORITÉ", "DÉBUT", "ÉCHÉANCE", "STATUT", "ACTION"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        # Crée une disposition horizontale: table à gauche, panneau agent à droite
        split = QHBoxLayout()
        left_container = QVBoxLayout()
        left_container.addWidget(self.table)
        split.addLayout(left_container, 3)

        # Panel Agent (droite)
        self.agent_frame = QFrame()
        self.agent_frame.setObjectName("AgentFrame")
        self.agent_frame.setFixedWidth(320)
        agent_layout = QVBoxLayout(self.agent_frame)
        agent_layout.setContentsMargins(16, 16, 16, 16)
        agent_title = QLabel("Agent — Tâches en retard")
        agent_title.setStyleSheet("font-weight:800; font-size:14px;")
        agent_layout.addWidget(agent_title)
        agent_layout.addStretch()

        split.addWidget(self.agent_frame, 1)

        layout.addLayout(split)

        footer = QHBoxLayout()
        footer.addStretch()

        btn_logout = QPushButton("Déconnexion")
        btn_logout.setObjectName("PrimaryAction")
        btn_logout.clicked.connect(self.logout_callback)

        footer.addWidget(btn_logout)
        layout.addLayout(footer)

        self.layout.addWidget(self.main_card)

        self.load_data()

    
    # ================= DATE =================
    def parse_end_date(self, value):
        if not value:
            return None

        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(value, fmt)
            except:
                pass

        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except:
            return None

    # ================= LOAD =================
    def load_data(self):
        try:
            resp = requests.get(f"{BACKEND_URL}/tasks/user/{self.user_id}", timeout=5)

            if resp.status_code != 200:
                self.table.setRowCount(0)
                return

            tasks = resp.json()

            # 🔥 DEBUG GLOBAL (TOUTES LES TÂCHES)
           

            self.table.setRowCount(len(tasks))
            logger_started = False
            now = datetime.now()
            overdue_tasks = []

            for row, task in enumerate(tasks):

                title = task.get("title", "")
                desc = task.get("description", "")
                priority = task.get("priority", "")
                start = task.get("start_date", "")
                end = task.get("end_date", "")

                raw_status = task.get("status")

                

                # 🔥 NORMALISATION
                status = str(raw_status).strip().lower()

                for col, v in enumerate([title, desc, priority, start, end]):
                    self.table.setItem(row, col, QTableWidgetItem(str(v)))

                end_date = self.parse_end_date(end)

                if end_date and status != "terminé" and now > end_date:
                    status = "en retard"
                    # Ajouter toute tâche dont la date de fin est dépassée
                    overdue_tasks.append(task)

                self.set_status(row, status)
                self.add_actions(row, task, status)

            # Met à jour le panneau agent avec les tâches en retard
            self.update_agent_panel(overdue_tasks)
            if overdue_tasks and not self._is_syncing_overdue:
                try:
                    ids = [t.get('id') for t in overdue_tasks]
                except:
                    ids = []
                if ids:
                    self.sync_overdue(ids)


        except Exception as e:
            print("LOAD ERROR:", e)

    # ================= STATUS UI =================
    def set_status(self, row, status):
        # 🔥 FORCER MINUSCULE ICI
        label = QLabel(str(status).lower())
        label.setAlignment(Qt.AlignCenter)
        label.setFixedWidth(100)

        style = "font-size:10px;font-weight:bold;border-radius:10px;padding:4px;"

        colors = {
            "en retard": "background:#FEE2E2;color:#991B1B;",
            "en cours": "background:#E0E7FF;color:#3730A3;",
            "terminé": "background:#D1FAE5;color:#065F46;",
            "non commencé": "background:#F3F4F6;color:#374151;",
        }

        label.setStyleSheet(style + colors.get(status, ""))

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.addWidget(label)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(0, 0, 0, 0)

        self.table.setCellWidget(row, 5, container)

    # ================= ACTIONS =================
    def add_actions(self, row, task, status):
        task_id = task.get("id")
        task_title = task.get("title", "")
        task_description = task.get("description", "")

        # 🔥 NORMALISATION FORTE
        s = str(status).strip().lower()
        s = s.replace("é", "e").replace("è", "e")

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        if "termine" in s:
            layout.addWidget(QLabel("✔"))

        elif "non" in s:
            btn = QPushButton("Démarrer")
            btn.setObjectName("StartBtn")
            btn.clicked.connect(lambda _, tid=task_id, t=task_title, d=task_description: self.update_status(tid, "commencer", t, d))
            layout.addWidget(btn)

        else:
            btn = QPushButton("Terminer")
            btn.setObjectName("FinishBtn")
            btn.clicked.connect(lambda _, tid=task_id, t=task_title, d=task_description: self.update_status(tid, "terminer", t, d))
            layout.addWidget(btn)

        self.table.setCellWidget(row, 6, container)
    
    

    def update_status(self, task_id, action, task_title="", task_description=""):
        try:
            import requests
            import os
            import subprocess
            import sys
            import psutil

            mapping = {
                "commencer": "en cours",
                "terminer": "terminé",
                # 'Pas terminé' laisse la tâche en retard
                "non_terminer": "en retard"
            }

            # 🔥 appel backend
            r = requests.put(
                f"{BACKEND_URL}/tasks/{task_id}/status",
                json={"new_status": mapping[action]},
                timeout=5
            )

            if r.status_code == 200:
                main_window = self.window()
                token = getattr(main_window, "token", None)

                if action == "commencer":
                    if self.user_id and token:
                        stop_file = f"stop_{self.user_id}.flag"
                        try:
                            if os.path.exists(stop_file):
                                os.remove(stop_file)
                        except:
                            pass

                        run_file = f"run_{self.user_id}_{task_id}.flag"
                        try:
                            with open(run_file, "w") as f:
                                f.write("RUN")
                        except:
                            pass

                        script_path = os.path.abspath(
                            os.path.join(os.path.dirname(__file__), "..", "utils", "activity_logger.py")
                        )
                        subprocess.Popen([
                            sys.executable,
                            script_path,
                            str(self.user_id),
                            str(token),
                            str(task_id),
                            str(task_title),
                            str(task_description)
                        ])
                        print("ACTIVITY LOGGER STARTED")

                elif action == "terminer":
                    stop_file = f"stop_{self.user_id}.flag"
                    try:
                        with open(stop_file, "w") as f:
                            f.write("STOP")
                    except:
                        pass

                    run_file = f"run_{self.user_id}_{task_id}.flag"
                    try:
                        if os.path.exists(run_file):
                            os.remove(run_file)
                    except:
                        pass

                    killed = 0
                    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                        try:
                            cmdline = proc.info.get('cmdline') or []
                            joined_cmdline = " ".join(cmdline)
                            if "activity_logger.py" in joined_cmdline or "activity_logger copy.py" in joined_cmdline:
                                proc.kill()
                                killed += 1
                        except:
                            pass

                    if main_window and hasattr(main_window, "logger_process") and main_window.logger_process:
                        try:
                            main_window.logger_process.terminate()
                            main_window.logger_process.wait(timeout=3)
                        except:
                            pass
                        main_window.logger_process = None

                    print(f"LOGGER STOPPED ({killed} process tués)")

                # 🔄 refresh table dans tous les cas
                self.load_data()

            else:
                print("Erreur API:", r.status_code, r.text)

        except Exception:
            import traceback
            print(traceback.format_exc())
    # ================= LOGOUT =================
    def logout_callback(self): 
        from services.auth_service import logout_user 
        from utils.relaunch import relaunch_app 
        from PySide6.QtWidgets import QMessageBox
        import os
        try: 
            # 1. logout backend 
            if self.token: 
                logout_user(self.token)
            # 2. STOP propre via fichier (méthode principale)
            stop_file = f"stop_{self.user_id}.flag" 
            with open(stop_file, "w") as f: 
                f.write("STOP")
            print("🛑 STOP FILE CREATED")
            for filename in os.listdir("."):
                if filename.startswith(f"run_{self.user_id}_") and filename.endswith(".flag"):
                    try:
                        os.remove(filename)
                    except:
                        pass
            # 3. STOP process principal (si stocké)
            if hasattr(self, "logger_process") and self.logger_process: 
                try:
                    self.logger_process.terminate() 
                    self.logger_process.wait(timeout=3) 
                except: 
                    pass 
                self.logger_process = None
            # 4. 🔥 FORCER arrêt de tous les activity_logger (sécurité)
            try:
                import psutil

                killed = 0
                targets = ("activity_logger.py", "activity_logger copy.py")

                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        cmdline = proc.info.get('cmdline') or []
                        joined_cmdline = " ".join(cmdline)
                        if any(target in joined_cmdline for target in targets):
                            proc.kill()
                            killed += 1
                    except: 
                        pass 

                print(f"🔥 {killed} process activity_logger stoppés")
            except ImportError: 
                print("⚠️ psutil non installé (pip install psutil)")
           # 5. 🔥 TRÈS IMPORTANT : fermer AVANT relancer
            from views.app_entry import LoginWindow

            
            login_window = LoginWindow()
            login_window.show()
            self.close()
        # 6. RELANCER LOGIN (ta fonction existante)
           #{} relaunch_app()
        except Exception as e:
            print("Erreur logout:", e)
    
    def update_agent_panel(self, overdue_tasks):
        try:
            layout = self.agent_frame.layout()
            # clear existing
            for i in reversed(range(layout.count())):
                w = layout.itemAt(i).widget()
                if w:
                    w.setParent(None)

            # Title
            title = QLabel("Agent — Tâches en retard")
            title.setStyleSheet("font-weight:800; font-size:14px;")
            layout.addWidget(title)

            if not overdue_tasks:
                info = QLabel("Aucune tâche en retard")
                info.setStyleSheet("color:#6B7280;margin-top:8px;")
                layout.addWidget(info)
                layout.addStretch()
                return

            # Ajouter chaque tâche
            for t in overdue_tasks:
                tid = t.get('id')
                w = QFrame()
                w.setStyleSheet('border:1px solid #F3F4F6;border-radius:8px;padding:8px;')
                wl = QVBoxLayout(w)
                wl.setContentsMargins(8,8,8,8)

                lbl = QLabel(str(t.get('title', 'Sans titre')))
                lbl.setStyleSheet('font-weight:700;')
                wl.addWidget(lbl)

                sub = QLabel(f"Échéance: {t.get('end_date', '')}")
                sub.setStyleSheet('color:#6B7280;font-size:12px;')
                wl.addWidget(sub)

                btn_row = QHBoxLayout()
                btn_yes = QPushButton("Terminé")
                btn_yes.setObjectName('FinishBtn')
                btn_yes.clicked.connect(lambda _, tid=tid, tt=t.get('title',''), td=t.get('description',''): self.update_status(tid, 'terminer', tt, td))

                btn_no = QPushButton("Pas terminé")
                btn_no.setObjectName('StartBtn')
                btn_no.clicked.connect(lambda _, tid=tid, tt=t.get('title',''), td=t.get('description',''): self.update_status(tid, 'non_terminer', tt, td))

                btn_row.addWidget(btn_yes)
                btn_row.addWidget(btn_no)
                wl.addLayout(btn_row)

                layout.addWidget(w)

            layout.addStretch()
        except Exception:
            import traceback
            print(traceback.format_exc())
          