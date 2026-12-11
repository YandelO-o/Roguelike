import json
import socket
import threading
import time

from mundo import MundoJuego
from protocolo import MAX_JUGADORES, PUERTO, enviar_json, recibir_json

# 0.0.0.0 permite aceptar conexiones locales y desde otras PCs en la red local
IP_ESCUCHA = "0.0.0.0"
TICKS_POR_SEGUNDO = 60

# Instancia del mundo del juego, sockets activos y lock para sincronizar hilos
mundo = MundoJuego()
clientes = {}
candado_estado = threading.Lock()
servidor_activo = True


# Envia el estado completo de la partida a todos los clientes conectados
def difundir_estado(ahora):
    mensaje = mundo.armar_estado(ahora)
    for id_jug, conexion in list(clientes.items()):
        try:
            enviar_json(conexion, mensaje)
        except OSError:
            print(f"[SERVIDOR] No se pudo enviar estado al jugador {id_jug}.")


# Hilo que actualiza el mundo a 60 ticks por segundo y manda el estado a todos
def bucle_juego():
    paso = 1.0 / TICKS_POR_SEGUNDO
    while servidor_activo:
        inicio = time.time()
        with candado_estado:
            if mundo.jugadores:
                mundo.actualizar(inicio)
                difundir_estado(inicio)
        espera = paso - (time.time() - inicio)
        if espera > 0:
            time.sleep(espera)


# Hilo dedicado a un cliente: recibe controles y delega la logica a MundoJuego
def atender_cliente(conexion, direccion):
    conexion.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    with candado_estado:
        id_jugador = mundo.agregar_jugador()
        if id_jugador is None:
            try:
                enviar_json(conexion, {"tipo": "lleno", "mensaje": "Sala llena (maximo 2 jugadores)."})
            except OSError:
                pass
            conexion.close()
            return

        clientes[id_jugador] = conexion
        print(f"[SERVIDOR] Jugador {id_jugador} conectado desde {direccion[0]}:{direccion[1]}")

        try:
            enviar_json(conexion, {"tipo": "bienvenida", "id": id_jugador})
            difundir_estado(time.time())
        except OSError:
            mundo.quitar_jugador(id_jugador)
            clientes.pop(id_jugador, None)
            conexion.close()
            return

    acumulado = b""
    try:
        while True:
            mensaje, acumulado = recibir_json(conexion, acumulado)
            if mensaje is None:
                break

            tipo = mensaje.get("tipo")
            ahora = time.time()

            with candado_estado:
                if id_jugador not in mundo.jugadores:
                    break
                if tipo == "entrada":
                    mundo.establecer_entrada(id_jugador, mensaje.get("dx", 0), mensaje.get("dy", 0))
                elif tipo == "disparar":
                    mundo.disparar_jugador(
                        id_jugador,
                        float(mensaje.get("objetivo_x", 0)),
                        float(mensaje.get("objetivo_y", 0)),
                        ahora,
                    )
                elif tipo == "reiniciar" and mundo.estado_juego in ("victoria", "derrota"):
                    mundo.reiniciar_partida()

    except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
        pass
    except (json.JSONDecodeError, ValueError, TypeError) as error:
        print(f"[SERVIDOR] Mensaje invalido del jugador {id_jugador}: {error}")
    finally:
        with candado_estado:
            mundo.quitar_jugador(id_jugador)
            clientes.pop(id_jugador, None)
            print(f"[SERVIDOR] Jugador {id_jugador} desconectado. Activos: {len(mundo.jugadores)}")
            if mundo.jugadores:
                difundir_estado(time.time())

        try:
            conexion.close()
        except OSError:
            pass


# Abre el socket TCP principal, lanza el hilo del juego y acepta conexiones entrantes
def iniciar_servidor():
    global servidor_activo

    socket_servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    socket_servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    socket_servidor.bind((IP_ESCUCHA, PUERTO))
    socket_servidor.listen()
    socket_servidor.settimeout(1.0)

    hilo_juego = threading.Thread(target=bucle_juego, daemon=True)
    hilo_juego.start()

    print(f"[SERVIDOR] PyRogue escuchando en {IP_ESCUCHA}:{PUERTO} (max {MAX_JUGADORES} jugadores, Ctrl+C para salir)")

    try:
        while True:
            try:
                conexion, direccion = socket_servidor.accept()
            except socket.timeout:
                continue

            hilo_cliente = threading.Thread(target=atender_cliente, args=(conexion, direccion), daemon=True)
            hilo_cliente.start()

    except KeyboardInterrupt:
        print("\n[SERVIDOR] Cerrando servidor...")
    finally:
        servidor_activo = False
        with candado_estado:
            for conexion in list(clientes.values()):
                try:
                    conexion.close()
                except OSError:
                    pass
            clientes.clear()
            mundo.jugadores.clear()
        socket_servidor.close()
        print("[SERVIDOR] Servidor detenido.")


if __name__ == "__main__":
    iniciar_servidor()
