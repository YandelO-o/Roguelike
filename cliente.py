import json
import socket
import sys
import threading

import pygame

from dibujo import crear_fuentes, dibujar_juego
from protocolo import (
    ALTO_VENTANA,
    ANCHO_VENTANA,
    IP_SERVIDOR,
    PUERTO,
    enviar_json,
    recibir_json,
)

FPS = 60

# Estado compartido entre el hilo de red y el bucle principal de Pygame
mundo_actual = {
    "estado_juego": "jugando",
    "sala": 1,
    "total_salas": 4,
    "es_sala_jefe": False,
    "oleada": 1,
    "total_oleadas": 1,
    "puerta_abierta": False,
    "paredes": [],
    "jugadores": {},
    "enemigos": [],
    "balas": [],
}
mi_id = None
conectado = True
texto_error = ""
candado_estado = threading.Lock()


# Hilo secundario que escucha al servidor para que la ventana de Pygame no se tilde
def escuchar_servidor(conexion):
    global mundo_actual, mi_id, conectado, texto_error

    acumulado = b""
    try:
        while True:
            mensaje, acumulado = recibir_json(conexion, acumulado)
            if mensaje is None:
                break

            tipo = mensaje.get("tipo")
            with candado_estado:
                if tipo == "bienvenida":
                    mi_id = mensaje.get("id")
                elif tipo == "estado":
                    mundo_actual = mensaje
                elif tipo == "lleno":
                    texto_error = mensaje.get("mensaje", "Sala llena.")
                    break

    except (ConnectionResetError, ConnectionAbortedError, OSError, json.JSONDecodeError):
        pass
    finally:
        with candado_estado:
            conectado = False


# Conecta el socket TCP, lee teclado y mouse a 60 FPS y delega el dibujado a dibujo.py
def iniciar_cliente(ip_destino):
    global conectado

    conexion = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        print(f"[CLIENTE] Conectando a {ip_destino}:{PUERTO}...")
        conexion.connect((ip_destino, PUERTO))
        conexion.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        print("[CLIENTE] Conectado al servidor!")
    except OSError as error:
        print(f"[CLIENTE] No se pudo conectar a {ip_destino}:{PUERTO}: {error}")
        print("[CLIENTE] Asegurate de ejecutar primero 'python servidor.py'.")
        conexion.close()
        return

    hilo_red = threading.Thread(target=escuchar_servidor, args=(conexion,), daemon=True)
    hilo_red.start()

    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO_VENTANA, ALTO_VENTANA))
    pygame.display.set_caption("PyRogue - Conectando...")
    reloj = pygame.time.Clock()
    fuentes = crear_fuentes()

    ejecutando = True
    titulo_actual = ""
    ultima_entrada = (0, 0)
    ultimo_envio_disparo = 0

    try:
        while ejecutando:
            ahora_ms = pygame.time.get_ticks()
            disparar_ahora = False
            reiniciar_ahora = False

            # Procesamos eventos de ventana, clic de disparo y tecla R para reiniciar
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    ejecutando = False
                elif evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        ejecutando = False
                    elif evento.key == pygame.K_r:
                        reiniciar_ahora = True
                elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    disparar_ahora = True

            # Si se mantiene apretado el clic izquierdo, enviamos disparos cada 100 ms
            if pygame.mouse.get_pressed()[0] and ahora_ms - ultimo_envio_disparo >= 100:
                disparar_ahora = True

            # Calculamos direccion con WASD o flechas
            teclas = pygame.key.get_pressed()
            dx = (1 if (teclas[pygame.K_d] or teclas[pygame.K_RIGHT]) else 0) - (1 if (teclas[pygame.K_a] or teclas[pygame.K_LEFT]) else 0)
            dy = (1 if (teclas[pygame.K_s] or teclas[pygame.K_DOWN]) else 0) - (1 if (teclas[pygame.K_w] or teclas[pygame.K_UP]) else 0)

            # Copiamos el estado recibido dentro del lock para pasarlo al modulo de dibujo
            with candado_estado:
                id_local = mi_id
                esta_conectado = conectado
                mensaje_error = texto_error
                datos = {
                    "estado_juego": mundo_actual["estado_juego"],
                    "sala": mundo_actual["sala"],
                    "total_salas": mundo_actual["total_salas"],
                    "es_sala_jefe": mundo_actual["es_sala_jefe"],
                    "oleada": mundo_actual["oleada"],
                    "total_oleadas": mundo_actual["total_oleadas"],
                    "puerta_abierta": mundo_actual["puerta_abierta"],
                    "paredes": list(mundo_actual["paredes"]),
                    "jugadores": {id_jug: dict(info) for id_jug, info in mundo_actual["jugadores"].items()},
                    "enemigos": [dict(e) for e in mundo_actual["enemigos"]],
                    "balas": [dict(b) for b in mundo_actual["balas"]],
                }

            # Enviamos al servidor solo cuando cambia el movimiento o hay disparo/reinicio
            if esta_conectado:
                try:
                    if (dx, dy) != ultima_entrada:
                        enviar_json(conexion, {"tipo": "entrada", "dx": dx, "dy": dy})
                        ultima_entrada = (dx, dy)
                    if disparar_ahora and datos["estado_juego"] == "jugando":
                        mx, my = pygame.mouse.get_pos()
                        enviar_json(conexion, {"tipo": "disparar", "objetivo_x": mx, "objetivo_y": my})
                        ultimo_envio_disparo = ahora_ms
                    if reiniciar_ahora and datos["estado_juego"] in ("victoria", "derrota"):
                        enviar_json(conexion, {"tipo": "reiniciar"})
                except OSError:
                    with candado_estado:
                        conectado = False

            nuevo_titulo = f"PyRogue - Jugador {id_local}" if id_local else "PyRogue - Conectando..."
            if nuevo_titulo != titulo_actual:
                pygame.display.set_caption(nuevo_titulo)
                titulo_actual = nuevo_titulo

            # Delegamos todo el dibujado del frame a dibujo.py
            dibujar_juego(pantalla, fuentes, datos, id_local, esta_conectado, mensaje_error, ahora_ms)
            pygame.display.flip()
            reloj.tick(FPS)

    finally:
        try:
            conexion.close()
        except OSError:
            pass
        pygame.quit()


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else IP_SERVIDOR
    iniciar_cliente(destino)
