from sqlalchemy import select

from backend.database.session import SessionLocal
from backend.models.project import Project
from backend.models.project_member import ProjectMember
from backend.repositories.project_member_repository import (
    ProjectMemberRepository,
)
from backend.repositories.user_repository import UserRepository
from backend.security.roles import ProjectRole


def main():
    print("=" * 45)
    print("NexoAI Hub - Administrador general")
    print("=" * 45)

    email = input("Correo del usuario existente: ")
    email = email.strip().lower()

    with SessionLocal() as db:
        repository = UserRepository(db)
        user = repository.get_by_email(email)

        if user is None:
            print("ERROR: El usuario no existe.")
            return

        if not user.is_active:
            print("ERROR: El usuario esta desactivado.")
            return

        print(f"Usuario: {user.full_name}")
        print(f"Correo: {user.email}")

        confirmation = input("Escriba CONFIRMAR para otorgar privilegios: ")

        if confirmation != "CONFIRMAR":
            print("Operacion cancelada.")
            return

        user.is_superuser = True

        membership_repository = ProjectMemberRepository(db)

        projects = db.scalars(select(Project)).all()

        assigned = 0

        for project in projects:
            members = membership_repository.list_by_project(project.id)

            if members:
                continue

            member = ProjectMember(
                user_id=user.id,
                project_id=project.id,
                role=ProjectRole.OWNER.value,
            )

            membership_repository.create(member)
            assigned += 1

        db.commit()

        print("Administrador general configurado.")
        print(f"Proyectos asignados: {assigned}")


if __name__ == "__main__":
    main()
