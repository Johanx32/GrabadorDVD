from database.queries import conectar


def aspirante_es_del_usuario(usuario_id: int, aspirante_id: int) -> bool:
    sql = """
        SELECT 1
        FROM usuario_aspirante
        WHERE usuario_id = %s AND aspirante_id = %s
        LIMIT 1
    """
    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (usuario_id, aspirante_id))
            return cur.fetchone() is not None
    finally:
        conn.close()


def asignar_aspirante_a_usuario(usuario_id: int, aspirante_id: int) -> None:
    sql = """
        INSERT INTO usuario_aspirante (usuario_id, aspirante_id)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING
    """
    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (usuario_id, aspirante_id))
        conn.commit()
    finally:
        conn.close()


def desasignar_aspirante_a_usuario(usuario_id: int, aspirante_id: int) -> None:
    sql = "DELETE FROM usuario_aspirante WHERE usuario_id=%s AND aspirante_id=%s"
    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (usuario_id, aspirante_id))
        conn.commit()
    finally:
        conn.close()
