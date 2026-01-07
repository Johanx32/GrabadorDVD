import psycopg2
from config_portable import load_cfg, ensure_dirs


# =========================================================
# CONEXIÓN POSTGRES
# =========================================================
def conectar():
    cfg = load_cfg()
    ensure_dirs(cfg)

    if cfg["BASE_DATOS"].get("TIPO", "postgres").lower() != "postgres":
        raise RuntimeError("Config inválida: BASE_DATOS.TIPO debe ser 'postgres'.")

    return psycopg2.connect(
        dbname=cfg["BASE_DATOS"].get("NOMBRE", "pistoleo"),
        user=cfg["BASE_DATOS"].get("USUARIO", "postgres"),
        password=cfg["BASE_DATOS"].get("PASSWORD", ""),
        host=cfg["BASE_DATOS"].get("HOST", "localhost"),
        port=int(cfg["BASE_DATOS"].get("PUERTO", "5432")),
    )


# =========================================================
# BÚSQUEDA ASPIRANTE (PISTOLEO CD)
# =========================================================
def buscar_aspirante(codigo_barras):
    """
    Retorna múltiples filas si el aspirante tiene varias convocatorias:
    id, codigo_barras, nombre, cedula, convocatoria, ruta_archivos
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT a.id,
                   a.codigo_barras,
                   a.nombre,
                   a.cedula,
                   c.nombre AS convocatoria,
                   c.ruta_archivos
            FROM aspirante a
            JOIN aspirante_convocatoria ac ON ac.aspirante_id = a.id
            JOIN convocatoria c ON c.id = ac.convocatoria_id
            WHERE a.codigo_barras = %s;
        """
        cur.execute(q, (codigo_barras,))
        return cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_codigo_barras_por_id(aspirante_id):
    """Retorna el codigo_barras del aspirante por ID."""
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT codigo_barras
            FROM aspirante
            WHERE id = %s
            LIMIT 1;
        """, (aspirante_id,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_codigo_sticker_por_id(aspirante_id):
    """Retorna el codigo_sticker del aspirante por ID."""
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT codigo_sticker
            FROM aspirante
            WHERE id = %s
            LIMIT 1;
        """, (aspirante_id,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_aspirante_id_por_codigo(codigo):
    """
    Busca el aspirante_id por un código que puede ser:
    - codigo_barras (carátula)
    - codigo_sticker (sticker)
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id
            FROM aspirante
            WHERE codigo_barras = %s OR codigo_sticker = %s
            LIMIT 1;
        """, (codigo, codigo))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# HISTORIAL DE PRODUCCIÓN
# =========================================================
def registrar_historial(aspirante_id):
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO historial_produccion (aspirante_id)
            VALUES (%s)
            RETURNING id;
        """, (aspirante_id,))
        historial_id = cur.fetchone()[0]
        conn.commit()
        return historial_id
    finally:
        try:
            conn.close()
        except Exception:
            pass


def actualizar_historial(historial_id, cd_grabado=None, sticker_impreso=None, verificado=None):
    """
    Actualiza solo los campos que se envían como NO None.
    Así no se sobrescribe lo anterior con False.
    """
    def _norm(v):
        if v is None:
            return None
        return bool(v)

    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            UPDATE historial_produccion
            SET cd_grabado = COALESCE(%s, cd_grabado),
                sticker_impreso = COALESCE(%s, sticker_impreso),
                verificado = COALESCE(%s, verificado),
                fecha = NOW()
            WHERE id = %s;
        """
        cur.execute(q, (_norm(cd_grabado), _norm(sticker_impreso), _norm(verificado), historial_id))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_aspirante_id_por_historial(historial_id: int):
    """Devuelve el aspirante_id asociado al historial_produccion actual."""
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT aspirante_id
            FROM historial_produccion
            WHERE id = %s
            LIMIT 1;
        """, (historial_id,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def ya_fue_grabado_por_codigo(codigo_caratula: str) -> bool:
    """
    Retorna True si el aspirante asociado a codigo_barras (carátula)
    ya tiene en historial_produccion un cd_grabado = TRUE.
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 1
            FROM historial_produccion h
            JOIN aspirante a ON a.id = h.aspirante_id
            WHERE a.codigo_barras = %s
              AND COALESCE(h.cd_grabado, FALSE) = TRUE
            LIMIT 1;
        """, (codigo_caratula,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def ya_fue_grabado_por_aspirante_id(aspirante_id: int) -> bool:
    """Retorna True si el aspirante ya tiene historial_produccion con cd_grabado=TRUE."""
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 1
            FROM historial_produccion
            WHERE aspirante_id = %s
              AND COALESCE(cd_grabado, FALSE) = TRUE
            LIMIT 1;
        """, (aspirante_id,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# EMPACADO SECUENCIAL (TABLA empacado) - PARA GUARDAR_WINDOW
# =========================================================
def obtener_siguiente_pendiente_empacado():
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT a.id,
                   a.codigo_barras,
                   a.consecutivo,
                   a.lote,
                   a.mesa,
                   a.cantidad
            FROM aspirante a
            LEFT JOIN empacado e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
            ORDER BY a.consecutivo ASC
            LIMIT 1;
        """
        cur.execute(q)
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_siguiente_despues_de(consecutivo_actual):
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT a.id,
                   a.codigo_barras,
                   a.consecutivo,
                   a.lote,
                   a.mesa,
                   a.cantidad
            FROM aspirante a
            LEFT JOIN empacado e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
              AND a.consecutivo > %s
            ORDER BY a.consecutivo ASC
            LIMIT 1;
        """
        cur.execute(q, (consecutivo_actual,))
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def buscar_aspirante_empacado_por_codigo(codigo_barras):
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT a.id, a.codigo_barras, a.consecutivo, a.lote, a.mesa, a.cantidad
            FROM aspirante a
            JOIN empacado e ON e.aspirante_id = a.id
            WHERE a.codigo_barras = %s
            LIMIT 1;
        """
        cur.execute(q, (codigo_barras,))
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def contar_pendientes_por_lote_mesa(lote, mesa):
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT COUNT(*)
            FROM aspirante a
            LEFT JOIN empacado e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
              AND a.lote = %s
              AND a.mesa = %s;
        """
        cur.execute(q, (lote, mesa))
        row = cur.fetchone()
        return int(row[0]) if row else 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


def registrar_empacado(aspirante_id):
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO empacado (aspirante_id, fecha)
            VALUES (%s, NOW())
            ON CONFLICT (aspirante_id) DO NOTHING;
        """, (aspirante_id,))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_pendiente_por_codigo(codigo_barras):
    """
    ✅ SOLO CARÁTULA (para flujos que lo requieran)
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT id, codigo_barras, consecutivo, lote, mesa, cantidad
            FROM aspirante
            WHERE codigo_barras = %s
            LIMIT 1;
        """
        cur.execute(q, (codigo_barras,))
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_siguiente_pendiente_por_mesa(mesa):
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT a.id, a.codigo_barras, a.consecutivo, a.lote, a.mesa, a.cantidad
            FROM aspirante a
            LEFT JOIN empacado e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
              AND a.mesa = %s
            ORDER BY a.consecutivo ASC
            LIMIT 1;
        """
        cur.execute(q, (mesa,))
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def contar_pendientes_por_mesa(mesa):
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT COUNT(*)
            FROM aspirante a
            LEFT JOIN empacado e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
              AND a.mesa = %s;
        """
        cur.execute(q, (mesa,))
        row = cur.fetchone()
        return int(row[0]) if row else 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# DATOS PARA EMPACAR (sticker/caratula) - PARA GUARDAR_WINDOW
# =========================================================
def obtener_mesa_y_posicion_por_codigo(codigo_barras):
    """
    Retorna la POSICIÓN REAL dentro de la mesa (no el consecutivo global)
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT mesa, posicion
            FROM (
                SELECT
                    codigo_barras,
                    mesa,
                    ROW_NUMBER() OVER (
                        PARTITION BY TRIM(COALESCE(mesa::text,''))
                        ORDER BY consecutivo
                    ) AS posicion
                FROM aspirante
            ) t
            WHERE codigo_barras = %s
            LIMIT 1;
        """, (codigo_barras,))
        row = cur.fetchone()
        if not row:
            raise ValueError("No se encontró aspirante con ese código de barras.")
        return row
    finally:
        try:
            conn.close()
        except Exception:
            pass

def obtener_datos_para_empacar(codigo):
    """
    Retorna: (aspirante_id, codigo_db, posicion_real, mesa, cantidad)
    Acepta carátula o sticker.
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT
                id,
                COALESCE(codigo_sticker, codigo_barras) AS codigo_db,
                posicion,
                mesa,
                cantidad
            FROM (
                SELECT
                    id,
                    codigo_barras,
                    codigo_sticker,
                    mesa,
                    cantidad,
                    ROW_NUMBER() OVER (
                        PARTITION BY TRIM(COALESCE(mesa::text,''))
                        ORDER BY consecutivo
                    ) AS posicion
                FROM aspirante
            ) t
            WHERE codigo_barras = %s
               OR codigo_sticker = %s
            LIMIT 1;
        """, (codigo, codigo))
        row = cur.fetchone()
        if not row:
            raise ValueError("No se encontró aspirante con ese código (carátula o sticker).")
        return row
    finally:
        try:
            conn.close()
        except Exception:
            pass

def ya_esta_empacado(codigo_barras):
    """True si ya fue empacado en tabla empacado buscando por carátula."""
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT 1
            FROM empacado e
            JOIN aspirante a ON a.id = e.aspirante_id
            WHERE a.codigo_barras = %s
            LIMIT 1;
        """
        cur.execute(q, (codigo_barras,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def ya_esta_empacado_por_id(aspirante_id):
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT 1
            FROM empacado
            WHERE aspirante_id = %s
            LIMIT 1;
        """
        cur.execute(q, (aspirante_id,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_datos_para_empacar_por_sticker(codigo: str):
    """(aspirante_id, codigo_sticker, consecutivo, mesa, cantidad)"""
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT id, codigo_sticker, consecutivo, mesa, cantidad
            FROM aspirante
            WHERE codigo_sticker = %s
            LIMIT 1;
        """
        cur.execute(q, (codigo,))
        row = cur.fetchone()
        if not row:
            raise ValueError("No se encontró aspirante con ese código STICKER.")
        return row
    finally:
        try:
            conn.close()
        except Exception:
            pass


def ya_esta_empacado_por_sticker(codigo: str) -> bool:
    conn = conectar()
    try:
        cur = conn.cursor()
        q = """
            SELECT 1
            FROM empacado e
            JOIN aspirante a ON a.id = e.aspirante_id
            WHERE a.codigo_sticker = %s
            LIMIT 1;
        """
        cur.execute(q, (codigo,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_nombre_cedula_por_id(aspirante_id: int):
    """Retorna (nombre, cedula)"""
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT nombre, cedula
            FROM aspirante
            WHERE id = %s
            LIMIT 1;
        """, (aspirante_id,))
        row = cur.fetchone()
        return (row[0], row[1]) if row else (None, None)
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# PRECINTO (tabla precinto)
# =========================================================
def precinto_existe(codigo_precinto: str) -> bool:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT 1 FROM precinto WHERE codigo_precinto = %s LIMIT 1;""", (codigo_precinto,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def precinto_esta_usado(codigo_precinto: str) -> bool:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT COALESCE(usado, FALSE)
            FROM precinto
            WHERE codigo_precinto = %s
            LIMIT 1;
        """, (codigo_precinto,))
        row = cur.fetchone()
        return bool(row[0]) if row else False
    finally:
        try:
            conn.close()
        except Exception:
            pass


def registrar_precinto_uso(codigo_precinto: str, historial_id: int | None = None):
    """
    Marca el precinto como usado. Si no existe, lo crea.
    Si tu tabla precinto no tiene historial_id, simplemente ignora el parámetro.
    """
    conn = conectar()
    try:
        cur = conn.cursor()

        # Intento compatible: si tu tabla precinto tiene historial_id, úsalo; si no, cae al plan B.
        try:
            cur.execute("""
                INSERT INTO precinto (codigo_precinto, usado, historial_id, fecha_uso)
                VALUES (%s, TRUE, %s, NOW())
                ON CONFLICT (codigo_precinto)
                DO UPDATE SET usado = TRUE,
                              historial_id = EXCLUDED.historial_id,
                              fecha_uso = NOW();
            """, (codigo_precinto, historial_id))
        except Exception:
            conn.rollback()
            cur.execute("""
                INSERT INTO precinto (codigo_precinto, usado, fecha_uso)
                VALUES (%s, TRUE, NOW())
                ON CONFLICT (codigo_precinto)
                DO UPDATE SET usado = TRUE, fecha_uso = NOW();
            """, (codigo_precinto,))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# CONTAR TOTAL POR MESA (arregla varchar=int)
# =========================================================
def contar_total_por_mesa(mesa) -> int:
    """
    Soporta mesa como '2' o 2 aunque en BD sea varchar.
    Evita error: character varying = integer
    """
    mesa_txt = str(mesa).strip()
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT COUNT(*)
            FROM aspirante
            WHERE TRIM(COALESCE(mesa::text,'')) = %s;
        """, (mesa_txt,))
        row = cur.fetchone()
        return int(row[0]) if row else 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# (LEGACY) REGISTRO EN empaque_final (si aún lo usa GuardarWindow)
# =========================================================
def ya_tiene_empaque_final(aspirante_id: int) -> bool:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 1
            FROM empaque_final
            WHERE aspirante_id = %s
            LIMIT 1;
        """, (aspirante_id,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def registrar_empaque_final(
    historial_id: int,
    aspirante_id: int,
    codigo_caratula: str,
    codigo_sticker: str | None,
    codigo_precinto: str,
    mesa: int | str,
    cantidad_mesa: int
):
    """
    ✅ Si tu tabla empaque_final existe y GuardarWindow la usa, esto queda.
    OJO: codigo_precinto aquí es NOT NULL, por eso NO debes llamarla por cada carátula en EmpacarWindow.
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO empaque_final(
                historial_id, aspirante_id,
                codigo_caratula, codigo_sticker, codigo_precinto,
                mesa, cantidad_mesa, fecha
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,NOW())
            ON CONFLICT (aspirante_id) DO NOTHING;
        """, (
            historial_id,
            aspirante_id,
            codigo_caratula,
            codigo_sticker,
            codigo_precinto,
            str(mesa).strip(),
            int(cantidad_mesa)
        ))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def actualizar_precinto_empaque_final_mesa(historial_id: int, mesa: int | str, codigo_precinto: str):
    """
    Asigna el mismo precinto a TODOS los registros de empaque_final
    de esa mesa y ese historial que aún NO tengan precinto.
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            UPDATE empaque_final
            SET codigo_precinto = %s
            WHERE historial_id = %s
              AND TRIM(COALESCE(mesa::text,'')) = %s
              AND (codigo_precinto IS NULL OR codigo_precinto = '');
        """, (codigo_precinto, historial_id, str(mesa).strip()))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_mesa_por_aspirante_id(aspirante_id: int):
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT mesa
            FROM aspirante
            WHERE id = %s
            LIMIT 1;
        """, (aspirante_id,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =========================================================
# =========================================================
# ✅✅ NUEVO: EMPAQUE FINAL (POR MESA) - PARA EmpacarWindow
# =========================================================
#   Tablas:
#     - empaque_final_items (registra carátulas en orden)
#     - empaque_final_mesa  (cierre mesa con precinto + cantidad)
# =========================================================
# =========================================================

def ensure_empaque_final_tables():
    """
    Crea tablas necesarias para EmpacarWindow (si no existen).
    No toca tus tablas antiguas.
    """
    conn = conectar()
    try:
        cur = conn.cursor()

        # Items por carátula (SIN precinto)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS empaque_final_items (
            id SERIAL PRIMARY KEY,
            mesa VARCHAR(20) NOT NULL,
            aspirante_id INTEGER NOT NULL UNIQUE,
            consecutivo INTEGER NOT NULL,
            codigo_caratula VARCHAR(120) NOT NULL,
            fecha TIMESTAMP DEFAULT NOW()
        );
        """)

        # Cierre de mesa (precinto + cantidad)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS empaque_final_mesa (
            id SERIAL PRIMARY KEY,
            mesa VARCHAR(20) NOT NULL UNIQUE,
            codigo_precinto VARCHAR(120) NOT NULL,
            cantidad INTEGER NOT NULL,
            historial_id INTEGER NULL,
            fecha TIMESTAMP DEFAULT NOW()
        );
        """)

        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_aspirante_por_caratula(codigo_caratula: str):
    """
    Para EmpacarWindow: SOLO carátula.
    Retorna: (id, codigo_barras, consecutivo, lote, mesa, cantidad)
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, codigo_barras, consecutivo, lote, mesa, cantidad
            FROM aspirante
            WHERE codigo_barras = %s
            LIMIT 1;
        """, (codigo_caratula,))
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def ya_registrado_empaque_final(aspirante_id: int) -> bool:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 1
            FROM empaque_final_items
            WHERE aspirante_id = %s
            LIMIT 1;
        """, (aspirante_id,))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def registrar_empaque_final_item(mesa: str, aspirante_id: int, consecutivo: int, codigo_caratula: str):
    """
    Inserta el item ya validado por orden.
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO empaque_final_items (mesa, aspirante_id, consecutivo, codigo_caratula, fecha)
            VALUES (%s,%s,%s,%s,NOW())
            ON CONFLICT (aspirante_id) DO NOTHING;
        """, (str(mesa).strip(), aspirante_id, int(consecutivo), str(codigo_caratula).strip()))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def obtener_siguiente_esperado_empaque_final_por_mesa(mesa: str):
    """
    Devuelve el siguiente aspirante NO registrado en empaque_final_items para esa mesa.
    Retorna mismo formato que aspirante:
      (id, codigo_barras, consecutivo, lote, mesa, cantidad)
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT a.id, a.codigo_barras, a.consecutivo, a.lote, a.mesa, a.cantidad
            FROM aspirante a
            LEFT JOIN empaque_final_items e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
              AND TRIM(COALESCE(a.mesa::text,'')) = %s
            ORDER BY a.consecutivo ASC
            LIMIT 1;
        """, (str(mesa).strip(),))
        return cur.fetchone()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def contar_pendientes_empaque_final_por_mesa(mesa: str) -> int:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT COUNT(*)
            FROM aspirante a
            LEFT JOIN empaque_final_items e ON e.aspirante_id = a.id
            WHERE e.aspirante_id IS NULL
              AND TRIM(COALESCE(a.mesa::text,'')) = %s;
        """, (str(mesa).strip(),))
        row = cur.fetchone()
        return int(row[0]) if row else 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


def mesa_ya_cerrada_empaque_final(mesa: str) -> bool:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 1
            FROM empaque_final_mesa
            WHERE TRIM(COALESCE(mesa::text,'')) = %s
            LIMIT 1;
        """, (str(mesa).strip(),))
        return cur.fetchone() is not None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def registrar_cierre_mesa_empaque_final(mesa: str, codigo_precinto: str, cantidad: int, historial_id: int | None = None):
    """
    Registra el cierre de la mesa con precinto + cantidad.
    """
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO empaque_final_mesa (mesa, codigo_precinto, cantidad, historial_id, fecha)
            VALUES (%s,%s,%s,%s,NOW())
            ON CONFLICT (mesa) DO NOTHING;
        """, (str(mesa).strip(), str(codigo_precinto).strip(), int(cantidad), historial_id))
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass
