from pathlib import Path
from sqlmodel import Field, Session, SQLModel, create_engine, select, text


# Modelo de la tabla de usuarios en la base de datos
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    email: str = Field(index=True, unique=True)
    password: str
    fav_house: str | None = None
    fav_work: str | None = None
    fav_1: str | None = None
    fav_2: str | None = None


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "database.db"

engine = create_engine(f"sqlite:///{DB_PATH}")
SQLModel.metadata.create_all(engine)

# Asegurar que las columnas de favoritos existan en bases de datos antiguas
with Session(engine) as session:
    for col in ("fav_house", "fav_work", "fav_1", "fav_2"):
        try:
            session.exec(text(f"ALTER TABLE user ADD COLUMN {col} VARCHAR"))
            session.commit()
        except Exception:
            session.rollback()


# Funciones de interacción con la base de datos
def register_user(name: str, email: str, password: str) -> User:
    with Session(engine) as session:
        existing_user = session.exec(select(User).where(User.email == email)).first()
        if existing_user:
            raise ValueError(f"El correo {email} ya está registrado.")

        new_user = User(name=name, email=email, password=password)
        session.add(new_user)
        session.commit()
        session.refresh(new_user)
        return new_user


def login(email: str, password: str) -> User | None:
    with Session(engine) as session:
        statement = select(User).where(User.email == email, User.password == password)
        return session.exec(statement).first()


def update_user(user_id: int, name: str, email: str, password: str) -> User:
    with Session(engine) as session:
        user = session.get(User, user_id)
        if not user:
            raise ValueError(f"Usuario con ID {user_id} no encontrado.")

        # Comprobar si el nuevo correo ya está registrado por otro usuario
        existing_user = session.exec(
            select(User).where(User.email == email, User.id != user_id)
        ).first()
        if existing_user:
            raise ValueError(f"El correo {email} ya está registrado por otro usuario.")

        user.name = name
        user.email = email
        user.password = password

        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def update_favorites(user_id: int, field: str, station: str | None) -> User:
    if field not in {"fav_house", "fav_work", "fav_1", "fav_2"}:
        raise ValueError("Campo de favorito no válido.")

    with Session(engine) as session:
        user = session.get(User, user_id)
        if not user:
            raise ValueError(f"Usuario con ID {user_id} no encontrado.")

        setattr(user, field, station)
        session.add(user)
        session.commit()
        session.refresh(user)
        return user