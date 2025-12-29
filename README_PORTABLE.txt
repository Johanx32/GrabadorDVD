SOFTWARE PISTOLEO CD - MODO 100% PORTABLE (SIN POSTGRES)

✅ Qué incluye este paquete:
- Base de datos SQLite: data/pistoleo.db
- Carpetas portables:
  - data/ASPIRANTES/<CONVOCATORIA>/<CEDULA>/
  - data/CD_TEMP/ (se recrea en cada grabación)
  - logs/
- Configuración por archivo: settings.ini

⚠️ Requisitos inevitables del PC:
- Si vas a grabar CDs: debe existir unidad CD/DVD.
- Para imprimir sticker: driver de la Zebra debe estar instalado.
- ImgBurn: por licencia NO se incluye aquí. Copia ImgBurn.exe a:
    tools/ImgBurn/ImgBurn.exe

------------------------------------------------------------
1) Cómo integrar las carpetas de aspirantes
------------------------------------------------------------
Copia tus carpetas dentro de:
  data/ASPIRANTES/

Estructura recomendada:
  data/ASPIRANTES/CNSC_2025/1234567890/...
  data/ASPIRANTES/FGN_2024/1234567890/...

En la BD (tabla convocatoria.c.ruta_archivos) guarda SOLO el nombre relativo:
  'CNSC_2025'   o   'FGN_2024'

Si tu BD vieja tenía rutas absolutas (ej: D:\ACUEDUCTO\CNSC_2025),
el programa toma automáticamente el último nombre de carpeta (CNSC_2025).

------------------------------------------------------------
2) Configuración rápida
------------------------------------------------------------
Edita settings.ini si cambiaste carpetas.

Por defecto:
BASE_ASPIRANTES=data/ASPIRANTES
IMGBURN=tools/ImgBurn/ImgBurn.exe

------------------------------------------------------------
3) Compilar a .exe (opcional)
------------------------------------------------------------
Puedes empaquetar con PyInstaller (one-folder).
Recomendado: generar dist/PistoleoCD/ y llevar toda esa carpeta.

------------------------------------------------------------
4) Migrar datos desde PostgreSQL (si venías de Postgres)
------------------------------------------------------------
Usa el script: migrar_postgres_a_sqlite.py
(primero activa el bloque postgres en settings.ini)
