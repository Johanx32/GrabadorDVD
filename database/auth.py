import bcrypt
from database.queries import conectar


def verificar_login(username: str, password: str):
    sql = """
        SELECT id, username, password_hash, nombre, rol, activo
        FROM usuarios
        WHERE username = %s
        LIMIT 1
    """
    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (username,))
            row = cur.fetchone()
            if not row:
                return None

            user_id, user, pw_hash, nombre, rol, activo = row

            if not activo:
                return None

            # por si llega como memoryview
            if isinstance(pw_hash, memoryview):
                pw_hash = pw_hash.tobytes().decode("utf-8")

            ok = bcrypt.checkpw(password.encode("utf-8"), pw_hash.encode("utf-8"))
            if not ok:
                return None

            return {
                "id": user_id,
                "username": user,
                "nombre": nombre or user,
                "rol": rol or "operador",
            }
    finally:
        conn.close()


def crear_usuario(username: str, password: str, nombre: str = "", rol: str = "operador"):
    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    sql = """
        INSERT INTO usuarios (username, password_hash, nombre, rol, activo)
        VALUES (%s, %s, %s, %s, TRUE)
        RETURNING id
    """

    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (username, pw_hash, nombre, rol))
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()
