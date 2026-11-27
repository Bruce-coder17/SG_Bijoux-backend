"""Crea el único usuario SUPER_ADMIN de SG Bijoux.

Este script se ejecuta desde la terminal local.
No existe un endpoint público para crear este usuario.
"""

from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.security import hash_password
from app.infrastructure.database.session import SessionLocal
from app.models.m1_auth_users.user import Persona, Rol, Usuario


def solicitar_datos() -> dict:
    """Solicita los datos iniciales del SUPER_ADMIN."""
    print("\n=== CREACIÓN DEL SUPER_ADMIN ===\n")
    first_name = input("Nombres: ").strip()
    last_name = input("Apellidos: ").strip()
    email = input("Correo electrónico: ").strip().lower()
    phone = input("Teléfono: ").strip()
    address = input("Dirección: ").strip()

    if not first_name or not last_name:
        raise ValueError("Los nombres y apellidos son obligatorios.")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Debes ingresar un correo electrónico válido.")
    if not phone or not address:
        raise ValueError("El teléfono y la dirección son obligatorios.")

    password = getpass("Crea una contraseña (mínimo 12 caracteres): ")
    confirmation = getpass("Confirma la contraseña: ")

    if len(password) < 12:
        raise ValueError("La contraseña debe tener al menos 12 caracteres.")
    if password != confirmation:
        raise ValueError("Las contraseñas no coinciden.")

    return {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone": phone,
        "address": address,
        "password": password,
    }


def crear_super_admin() -> None:
    """Crea el SUPER_ADMIN si todavía no existe ninguno en sg_bijoux."""
    db = SessionLocal()
    try:
        # 1. Asegurar que exista el rol SUPER_ADMIN en la tabla rol
        super_rol = db.scalar(
            select(Rol).where(Rol.nombre_rol == "SUPER_ADMIN")
        )
        if super_rol is None:
            super_rol = Rol(nombre_rol="SUPER_ADMIN")
            db.add(super_rol)
            db.flush()

        # 2. Comprobar si ya existe un SUPER_ADMIN
        existing_admin = db.scalar(
            select(Persona).where(Persona.ROL_id_rol == super_rol.id_rol)
        )
        if existing_admin:
            print(
                "\nNo se puede crear otro SUPER_ADMIN."
                "\nYa existe uno registrado en SG Bijoux."
            )
            return

        # 3. Solicitar los datos por consola
        datos = solicitar_datos()

        # 4. Comprobar si el correo ya está registrado
        existing_email = db.scalar(
            select(Persona).where(Persona.per_correo == datos["email"])
        )
        if existing_email:
            raise ValueError("Ese correo electrónico ya está registrado.")

        # 5. Hashear contraseña con Argon2id
        password_hash = hash_password(datos["password"])

        # 6. Crear registro en personas y en usuario
        super_admin = Persona(
            per_nombre=datos["first_name"][:60],
            per_apellido=datos["last_name"][:60],
            per_telefono=datos["phone"].encode("utf-8")[:60],
            per_direccion=datos["address"].encode("utf-8")[:60],
            per_correo=datos["email"][:60],
            ROL_id_rol=super_rol.id_rol,
        )
        db.add(super_admin)
        db.flush()

        user_name = datos["email"].split("@")[0][:45] or "superadmin"
        cuenta_usuario = Usuario(
            Personas_id_persona=super_admin.id_persona,
            user_name=user_name,
            password_p=password_hash.encode("utf-8"),
        )
        db.add(cuenta_usuario)
        db.commit()
        db.refresh(super_admin)

        print("\nSUPER_ADMIN creado correctamente.")
        print(f"Identificador: {super_admin.id_persona}")
        print(f"Correo: {super_admin.per_correo}")
        print("La contraseña se almacenó mediante Argon2id.")

    except IntegrityError:
        db.rollback()
        print(
            "\nNo se pudo crear el SUPER_ADMIN."
            "\nLa base de datos rechazó el registro por una restricción"
            " de unicidad. Es posible que otro proceso haya creado"
            " el administrador o que el correo ya exista."
        )
    except (ValueError, SQLAlchemyError) as error:
        db.rollback()
        print(f"\nNo se pudo completar la operación: {error}")
    finally:
        db.close()


if __name__ == "__main__":
    crear_super_admin()