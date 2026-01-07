from database.queries import obtener_datos_para_empacar

# Usa un código REAL (sticker o carátula)
codigo_prueba = "L1003"

resultado = obtener_datos_para_empacar(codigo_prueba)

print("RESULTADO:", resultado)
print("ID:", resultado[0])
print("CODIGO:", resultado[1])
print("POSICION:", resultado[2])
print("MESA:", resultado[3])
print("CANTIDAD:", resultado[4])
