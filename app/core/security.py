"""Utilidades de hash y verificación de contraseñas para SG Bijoux."""

import re
from pwdlib import PasswordHash

# Algoritmo Argon2id recomendado para proteger contraseñas en base de datos
password_hasher = PasswordHash.recommended()

# Regla de SG Bijoux: entre 8 y 16 caracteres, al menos 1 mayúscula, 1 minúscula y 1 número
PASSWORD_POLICY_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[A-Za-z\d@$!%*?&#._-]{8,16}$")


def validate_password_policy(password: str) -> None:
    """Valida que la contraseña cumpla con 8-16 caracteres, mayúscula, minúscula y número."""
    if not (8 <= len(password) <= 16):
        raise ValueError("La contraseña debe tener entre 8 y 16 caracteres.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")
    if not re.search(r"[a-z]", password):
        raise ValueError("La contraseña debe incluir al menos una letra minúscula.")
    if not re.search(r"\d", password):
        raise ValueError("La contraseña debe incluir al menos un número.")
    if not PASSWORD_POLICY_REGEX.match(password):
        raise ValueError("La contraseña contiene caracteres no permitidos.")


def hash_password(password: str) -> str:
    """Valida la política de seguridad y devuelve el hash Argon2id de la contraseña."""
    validate_password_policy(password)
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica si una contraseña en texto plano coincide con su hash almacenado."""
    return password_hasher.verify(plain_password, hashed_password)