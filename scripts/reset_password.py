from getpass import getpass

from backend.database.session import SessionLocal
from backend.repositories.user_repository import UserRepository
from backend.security.password import hash_password


def main():
    print("=" * 45)
    print("NexoAI Hub - Restablecer contraseña")
    print("=" * 45)

    email = input("Correo del usuario: ").strip().lower()

    with SessionLocal() as db:
        repository = UserRepository(db)
        user = repository.get_by_email(email)

        if user is None:
            print("Usuario no encontrado.")
            return

        print(f"Usuario: {user.full_name}")
        print(f"Administrador: {user.is_superuser}")

        password = getpass("Nueva contraseña: ")
        confirmation = getpass("Repetir contraseña: ")

        if not 12 <= len(password) <= 128:
            print("La contraseña debe tener entre 12 y 128 caracteres.")
            return

        if password != confirmation:
            print("Las contraseñas no coinciden.")
            return

        confirm = input("Escriba CONFIRMAR para continuar: ")

        if confirm != "CONFIRMAR":
            print("Operacion cancelada.")
            return

        user.password_hash = hash_password(password)

        db.commit()

        print("Contraseña actualizada correctamente.")


if __name__ == "__main__":
    main()
