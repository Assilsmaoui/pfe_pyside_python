# Nouvelle méthode pour récupérer l'historique des notifications d'un utilisateur
def get_user_notifications(user_id):
    try:
        url = f"{BACKEND_URL}/notifications/user/{user_id}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()  # On suppose que la réponse est une liste de notifications
    except requests.RequestException as e:
        return []
# Service pour interagir avec le backend FastAPI
import requests
from config.settings import BACKEND_URL
from models.backend_response import parse_backend_response

def get_hello_message():
    try:
        response = requests.get(f"{BACKEND_URL}/hello")
        response.raise_for_status()
        return parse_backend_response(response.json())
    except requests.RequestException as e:
        return f"Erreur lors de la connexion au backend: {e}"

# Nouvelle méthode pour récupérer les tâches d'un utilisateur
def get_user_tasks(user_id):
    try:
        url = f"{BACKEND_URL}/tasks/user/{user_id}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()  # On suppose que la réponse est une liste de tâches
    except requests.RequestException as e:
        return f"Erreur lors de la récupération des tâches: {e}"


def create_activity_log(log_data, token):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.post(
        f"{BACKEND_URL}/activity_logs",
        json=log_data,
        headers=headers,
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def update_activity_log_summary(screenshot_id, ocr_text):
    response = requests.patch(
        f"{BACKEND_URL}/activity_logs/{screenshot_id}/summary",
        json={"ocr_text": ocr_text},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()
