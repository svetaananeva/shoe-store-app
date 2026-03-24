from app.repositories.auth_repository import get_user_by_credentials


def authenticate(login: str, password: str):
    if not login.strip() or not password.strip():
        return None
    return get_user_by_credentials(login, password)