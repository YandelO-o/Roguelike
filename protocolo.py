import json

# IP local para probar en la misma PC (en red local se usa la IP del servidor)
IP_SERVIDOR = "127.0.0.1"
PUERTO = 5555

# Medidas de la ventana, barra superior y entidades del juego
ANCHO_VENTANA = 800
ALTO_VENTANA = 600
ALTO_BARRA = 48
TAMANO_JUGADOR = 36
VELOCIDAD_JUGADOR = 4.5
TAMANO_ENEMIGO = 32
TAMANO_ENEMIGO_CIRCULAR = 38
TAMANO_JEFE = 76
TAMANO_BALA = 10

# Reglas base compartidas entre servidor y cliente
MAX_JUGADORES = 2
MAX_VIDAS = 3
RECT_PUERTA = [ANCHO_VENTANA - 36, ALTO_BARRA + 220, 36, 110]

TAMANO_BUFFER = 4096


# En TCP los datos viajan como flujo continuo, por eso cada JSON termina en \n para que no lleguen pegados ni cortados
def enviar_json(conexion, datos):
    mensaje = (json.dumps(datos) + "\n").encode("utf-8")
    # sendall asegura que se envien todos los bytes completos
    conexion.sendall(mensaje)


# Lee bytes hasta encontrar un \n y devuelve el JSON decodificado junto con lo que sobro en el buffer
def recibir_json(conexion, acumulado=b""):
    # Si el mensaje llego cortado, seguimos leyendo hasta que aparezca el \n
    while b"\n" not in acumulado:
        bloque = conexion.recv(TAMANO_BUFFER)
        # Si recv devuelve vacio es porque el otro extremo cerro la conexion
        if not bloque:
            return None, b""
        acumulado += bloque

    # Corta en el primer \n y guarda el resto por si llegaron dos mensajes pegados
    linea, resto = acumulado.split(b"\n", 1)
    mensaje = json.loads(linea.decode("utf-8"))
    return mensaje, resto
