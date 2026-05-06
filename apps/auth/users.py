import os
import hashlib
from typing import Dict, Any

class User:
    def __init__(self, id: str, email: str, password_hash: str, organization_id: str, role: str):
        self.id = id
        self.email = email
        self.password_hash = password_hash
        self.organization_id = organization_id
        self.role = role

_users: Dict[str, User] = {}

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(data: Dict[str, Any]) -> User:
    user = User(data["id"], data["email"], hash_password(data["password"]), data["organization_id"], data["role"])
    _users[user.id] = user
    return user

def authenticate_user(email: str, password: str) -> User:
    for user in _users.values():
        if user.email == email and user.password_hash == hash_password(password):
            return user
    return None
