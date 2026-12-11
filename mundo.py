import math
import random
import time

from mapas import COLORES_JUGADORES, PUNTOS_APARICION, SALAS
from protocolo import (
    ALTO_BARRA,
    ALTO_VENTANA,
    ANCHO_VENTANA,
    MAX_JUGADORES,
    MAX_VIDAS,
    RECT_PUERTA,
    TAMANO_BALA,
    TAMANO_ENEMIGO,
    TAMANO_ENEMIGO_CIRCULAR,
    TAMANO_JEFE,
    TAMANO_JUGADOR,
    VELOCIDAD_JUGADOR,
)

# Constantes de combate, velocidades y tiempos de espera
ESPERA_DISPARO = 0.25
TIEMPO_INVULNERABLE = 1.2
ESPERA_OLEADA = 0.7
VELOCIDAD_BALA = 10.0
VELOCIDAD_BALA_ENEMIGO = 4.8
VELOCIDAD_BALA_CIRCULAR = 4.0
VELOCIDAD_BALA_JEFE = 5.5
VELOCIDAD_BALA_JEFE_RAPIDA = 7.2
VELOCIDAD_BALA_JEFE_ANILLO = 4.5
ESPERA_DISPARO_BASICO = 2.0
ESPERA_DISPARO_CIRCULAR = 2.6
VIDA_ENEMIGO = 3
VIDA_ENEMIGO_CIRCULAR = 5
VIDA_JEFE = 36


# Limita un numero entre un minimo y un maximo
def limitar(valor, minimo, maximo):
    return max(minimo, min(valor, maximo))


# Devuelve True si dos rectangulos se superponen
def hay_colision(x1, y1, ancho1, alto1, x2, y2, ancho2, alto2):
    return x1 < x2 + ancho2 and x1 + ancho1 > x2 and y1 < y2 + alto2 and y1 + alto1 > y2


# Mueve un cuadrado eje por eje respetando bordes y obstaculos de la sala
def mover_con_paredes(x, y, tamano, dx, dy, paredes):
    nuevo_x = limitar(x + dx, 0, ANCHO_VENTANA - tamano)
    if not any(hay_colision(nuevo_x, y, tamano, tamano, *pared) for pared in paredes):
        x = nuevo_x

    nuevo_y = limitar(y + dy, ALTO_BARRA, ALTO_VENTANA - tamano)
    if not any(hay_colision(x, nuevo_y, tamano, tamano, *pared) for pared in paredes):
        y = nuevo_y

    return x, y


# Encapsula todo el estado de la partida y la logica autoritativa del juego
class MundoJuego:
    def __init__(self):
        self.jugadores = {}
        self.enemigos = []
        self.balas = []
        self.estado_juego = "jugando"
        self.indice_sala = 0
        self.oleada_actual = 1
        self.total_oleadas = 1
        self.puerta_abierta = False
        self.proxima_oleada_en = 0.0

    # Agrega un jugador nuevo si hay lugar y devuelve su ID (o None si esta llena)
    def agregar_jugador(self):
        if len(self.jugadores) >= MAX_JUGADORES:
            return None

        es_primer_jugador = len(self.jugadores) == 0
        id_jugador = "1" if "1" not in self.jugadores else "2"
        inicio_x, inicio_y = PUNTOS_APARICION[id_jugador]

        self.jugadores[id_jugador] = {
            "id": id_jugador,
            "x": inicio_x,
            "y": inicio_y,
            "color": list(COLORES_JUGADORES[id_jugador]),
            "vidas": MAX_VIDAS,
            "vivo": True,
            "invulnerable_hasta": 0.0,
            "ultimo_disparo": 0.0,
            "entrada_dx": 0,
            "entrada_dy": 0,
        }

        if es_primer_jugador:
            self.reiniciar_partida()

        return id_jugador

    # Elimina un jugador al desconectarse y revisa si la partida queda sin vivos
    def quitar_jugador(self, id_jugador):
        self.jugadores.pop(id_jugador, None)
        if not self.jugadores:
            self.enemigos.clear()
            self.balas.clear()
        elif self.estado_juego == "jugando" and not any(j["vivo"] for j in self.jugadores.values()):
            self.estado_juego = "derrota"
            self.balas.clear()

    # Guarda la direccion de movimiento actual de un jugador
    def establecer_entrada(self, id_jugador, dx, dy):
        jugador = self.jugadores.get(id_jugador)
        if jugador is not None:
            jugador["entrada_dx"] = limitar(int(dx), -1, 1)
            jugador["entrada_dy"] = limitar(int(dy), -1, 1)

    # Reinicia toda la partida desde la sala 1 con todos los jugadores vivos y 3 vidas
    def reiniciar_partida(self):
        self.estado_juego = "jugando"
        for id_jug, jugador in self.jugadores.items():
            jugador["x"], jugador["y"] = PUNTOS_APARICION[id_jug]
            jugador["vidas"] = MAX_VIDAS
            jugador["vivo"] = True
            jugador["invulnerable_hasta"] = 0.0
            jugador["ultimo_disparo"] = 0.0
            jugador["entrada_dx"] = 0
            jugador["entrada_dy"] = 0
        self.iniciar_sala(0)

    # Prepara una sala nueva, ubica a los jugadores vivos y genera la primera oleada o el Jefe
    def iniciar_sala(self, indice):
        self.indice_sala = indice
        self.enemigos.clear()
        self.balas.clear()
        self.puerta_abierta = False
        self.proxima_oleada_en = 0.0

        for id_jug, jugador in self.jugadores.items():
            if jugador["vivo"]:
                jugador["x"], jugador["y"] = PUNTOS_APARICION[id_jug]

        if self.indice_sala == len(SALAS) - 1:
            self.total_oleadas = 1
            self.oleada_actual = 1
            self.enemigos.append({
                "clase": "jefe",
                "x": 620.0,
                "y": 270.0,
                "tamano": TAMANO_JEFE,
                "vida": VIDA_JEFE,
                "vida_max": VIDA_JEFE,
                "velocidad": 1.6,
                "es_jefe": True,
                "proximo_disparo": time.time() + 1.0,
                "paso_ataque": 0,
            })
        else:
            self.total_oleadas = random.randint(1, 3)
            self.oleada_actual = 1
            self.generar_oleada()

    # Busca una posicion libre en la mitad derecha de la sala para un enemigo
    def buscar_aparicion_enemigo(self, tamano, paredes):
        vivos = [j for j in self.jugadores.values() if j["vivo"]]
        for _ in range(50):
            ex = float(random.randint(360, ANCHO_VENTANA - tamano - 24))
            ey = float(random.randint(ALTO_BARRA + 24, ALTO_VENTANA - tamano - 24))
            if any(hay_colision(ex, ey, tamano, tamano, *pared) for pared in paredes):
                continue
            if any(math.hypot(ex - j["x"], ey - j["y"]) < 150 for j in vivos):
                continue
            return ex, ey
        return float(ANCHO_VENTANA - tamano - 40), float(ALTO_BARRA + 40)

    # Crea la oleada actual mezclando al azar enemigos basicos y circulares
    def generar_oleada(self):
        paredes = SALAS[self.indice_sala]
        ahora = time.time()
        cantidad = 2 + self.indice_sala + self.oleada_actual
        for _ in range(cantidad):
            if random.random() < 0.4:
                ex, ey = self.buscar_aparicion_enemigo(TAMANO_ENEMIGO_CIRCULAR, paredes)
                self.enemigos.append({
                    "clase": "circular",
                    "x": ex,
                    "y": ey,
                    "tamano": TAMANO_ENEMIGO_CIRCULAR,
                    "vida": VIDA_ENEMIGO_CIRCULAR,
                    "vida_max": VIDA_ENEMIGO_CIRCULAR,
                    "velocidad": random.uniform(1.1, 1.4),
                    "es_jefe": False,
                    "proximo_disparo": ahora + random.uniform(1.2, 2.4),
                    "paso_ataque": 0,
                })
            else:
                ex, ey = self.buscar_aparicion_enemigo(TAMANO_ENEMIGO, paredes)
                self.enemigos.append({
                    "clase": "basico",
                    "x": ex,
                    "y": ey,
                    "tamano": TAMANO_ENEMIGO,
                    "vida": VIDA_ENEMIGO,
                    "vida_max": VIDA_ENEMIGO,
                    "velocidad": random.uniform(1.8, 2.4),
                    "es_jefe": False,
                    "proximo_disparo": ahora + random.uniform(1.0, 2.0),
                    "paso_ataque": 0,
                })

    # Resta una vida al jugador con invulnerabilidad corta y revisa si es Game Over
    def danar_jugador(self, jugador, ahora):
        if not jugador["vivo"] or ahora < jugador["invulnerable_hasta"]:
            return

        jugador["vidas"] -= 1
        jugador["invulnerable_hasta"] = ahora + TIEMPO_INVULNERABLE

        if jugador["vidas"] <= 0:
            jugador["vidas"] = 0
            jugador["vivo"] = False
            jugador["entrada_dx"] = 0
            jugador["entrada_dy"] = 0

            if self.jugadores and not any(j["vivo"] for j in self.jugadores.values()):
                self.estado_juego = "derrota"
                self.balas.clear()

    # Crea una bala a partir de un centro, un angulo y una velocidad
    def crear_bala_angulo(self, cx, cy, angulo, velocidad, dueno):
        self.balas.append({
            "x": cx - TAMANO_BALA / 2,
            "y": cy - TAMANO_BALA / 2,
            "vx": math.cos(angulo) * velocidad,
            "vy": math.sin(angulo) * velocidad,
            "dueno": dueno,
        })

    # Crea una bala disparada por un jugador hacia la posicion del mouse
    def disparar_jugador(self, id_jugador, objetivo_x, objetivo_y, ahora):
        jugador = self.jugadores.get(id_jugador)
        if jugador is None or self.estado_juego != "jugando" or not jugador["vivo"]:
            return
        if ahora - jugador["ultimo_disparo"] < ESPERA_DISPARO:
            return

        cx = jugador["x"] + TAMANO_JUGADOR / 2
        cy = jugador["y"] + TAMANO_JUGADOR / 2
        distancia = math.hypot(objetivo_x - cx, objetivo_y - cy)
        if distancia < 1:
            return

        jugador["ultimo_disparo"] = ahora
        self.balas.append({
            "x": cx - TAMANO_BALA / 2,
            "y": cy - TAMANO_BALA / 2,
            "vx": (objetivo_x - cx) / distancia * VELOCIDAD_BALA,
            "vy": (objetivo_y - cy) / distancia * VELOCIDAD_BALA,
            "dueno": "jugador",
        })

    # Ejecuta el patron de ataque de cada enemigo segun su clase
    def atacar_enemigo(self, enemigo, objetivo, ahora):
        ex = enemigo["x"] + enemigo["tamano"] / 2
        ey = enemigo["y"] + enemigo["tamano"] / 2
        px = objetivo["x"] + TAMANO_JUGADOR / 2
        py = objetivo["y"] + TAMANO_JUGADOR / 2
        angulo_base = math.atan2(py - ey, px - ex)

        if enemigo["clase"] == "basico":
            self.crear_bala_angulo(ex, ey, angulo_base, VELOCIDAD_BALA_ENEMIGO, "enemigo")
            enemigo["proximo_disparo"] = ahora + ESPERA_DISPARO_BASICO

        elif enemigo["clase"] == "circular":
            for i in range(8):
                angulo = (2 * math.pi * i) / 8
                self.crear_bala_angulo(ex, ey, angulo, VELOCIDAD_BALA_CIRCULAR, "enemigo")
            enemigo["proximo_disparo"] = ahora + ESPERA_DISPARO_CIRCULAR

        elif enemigo["clase"] == "jefe":
            paso = enemigo["paso_ataque"]
            if paso in (0, 1, 2):
                self.crear_bala_angulo(ex, ey, angulo_base, VELOCIDAD_BALA_JEFE_RAPIDA, "jefe")
                enemigo["proximo_disparo"] = ahora + (0.35 if paso < 2 else 0.8)
            elif paso == 3:
                for desvio in (-0.44, -0.22, 0.0, 0.22, 0.44):
                    self.crear_bala_angulo(ex, ey, angulo_base + desvio, VELOCIDAD_BALA_JEFE, "jefe")
                enemigo["proximo_disparo"] = ahora + 0.9
            else:
                for i in range(12):
                    angulo = angulo_base + (2 * math.pi * i) / 12
                    self.crear_bala_angulo(ex, ey, angulo, VELOCIDAD_BALA_JEFE_ANILLO, "jefe")
                enemigo["proximo_disparo"] = ahora + 1.0
            enemigo["paso_ataque"] = (paso + 1) % 5

    # Avanza un paso de simulacion: jugadores, balas, enemigos, oleadas y puerta
    def actualizar(self, ahora):
        if not self.jugadores or self.estado_juego != "jugando":
            return

        paredes = SALAS[self.indice_sala]
        vivos = [j for j in self.jugadores.values() if j["vivo"]]

        # Movemos a cada jugador vivo respetando las paredes de la sala
        for jugador in vivos:
            dx = jugador["entrada_dx"]
            dy = jugador["entrada_dy"]
            if dx != 0 or dy != 0:
                largo = math.hypot(dx, dy)
                jugador["x"], jugador["y"] = mover_con_paredes(
                    jugador["x"],
                    jugador["y"],
                    TAMANO_JUGADOR,
                    (dx / largo) * VELOCIDAD_JUGADOR,
                    (dy / largo) * VELOCIDAD_JUGADOR,
                    paredes,
                )

        # Movemos todas las balas y revisamos colisiones con bordes, paredes, enemigos y jugadores
        balas_activas = []
        for bala in self.balas:
            bala["x"] += bala["vx"]
            bala["y"] += bala["vy"]

            fuera = (
                bala["x"] < 0
                or bala["x"] + TAMANO_BALA > ANCHO_VENTANA
                or bala["y"] < ALTO_BARRA
                or bala["y"] + TAMANO_BALA > ALTO_VENTANA
            )
            if fuera or any(hay_colision(bala["x"], bala["y"], TAMANO_BALA, TAMANO_BALA, *pared) for pared in paredes):
                continue

            impacto = False
            if bala["dueno"] == "jugador":
                for enemigo in list(self.enemigos):
                    if hay_colision(
                        bala["x"], bala["y"], TAMANO_BALA, TAMANO_BALA,
                        enemigo["x"], enemigo["y"], enemigo["tamano"], enemigo["tamano"],
                    ):
                        enemigo["vida"] -= 1
                        impacto = True
                        if enemigo["vida"] <= 0:
                            self.enemigos.remove(enemigo)
                            if enemigo["es_jefe"]:
                                self.estado_juego = "victoria"
                                self.balas.clear()
                                return
                        break
            else:
                for jugador in vivos:
                    if hay_colision(
                        bala["x"], bala["y"], TAMANO_BALA, TAMANO_BALA,
                        jugador["x"], jugador["y"], TAMANO_JUGADOR, TAMANO_JUGADOR,
                    ):
                        self.danar_jugador(jugador, ahora)
                        impacto = True
                        break

            if not impacto:
                balas_activas.append(bala)

        self.balas = balas_activas
        if self.estado_juego != "jugando":
            return

        # Cada enemigo persigue al jugador vivo mas cercano y ataca segun su clase
        vivos = [j for j in self.jugadores.values() if j["vivo"]]
        for enemigo in self.enemigos:
            if not vivos:
                break
            objetivo = min(vivos, key=lambda j: math.hypot(j["x"] - enemigo["x"], j["y"] - enemigo["y"]))
            ex = enemigo["x"] + enemigo["tamano"] / 2
            ey = enemigo["y"] + enemigo["tamano"] / 2
            px = objetivo["x"] + TAMANO_JUGADOR / 2
            py = objetivo["y"] + TAMANO_JUGADOR / 2
            distancia = math.hypot(px - ex, py - ey)
            if distancia > 1:
                enemigo["x"], enemigo["y"] = mover_con_paredes(
                    enemigo["x"],
                    enemigo["y"],
                    enemigo["tamano"],
                    (px - ex) / distancia * enemigo["velocidad"],
                    (py - ey) / distancia * enemigo["velocidad"],
                    paredes,
                )

            if ahora >= enemigo["proximo_disparo"]:
                self.atacar_enemigo(enemigo, objetivo, ahora)

            for jugador in vivos:
                if hay_colision(
                    enemigo["x"], enemigo["y"], enemigo["tamano"], enemigo["tamano"],
                    jugador["x"], jugador["y"], TAMANO_JUGADOR, TAMANO_JUGADOR,
                ):
                    self.danar_jugador(jugador, ahora)

        if self.estado_juego != "jugando":
            return

        # Pasamos de oleada o abrimos la puerta al limpiar la sala normal
        if self.indice_sala < len(SALAS) - 1 and not self.enemigos and not self.puerta_abierta:
            if self.oleada_actual < self.total_oleadas:
                if self.proxima_oleada_en == 0.0:
                    self.proxima_oleada_en = ahora + ESPERA_OLEADA
                elif ahora >= self.proxima_oleada_en:
                    self.oleada_actual += 1
                    self.proxima_oleada_en = 0.0
                    self.generar_oleada()
            else:
                self.puerta_abierta = True

        # Si la puerta esta abierta y un jugador vivo la toca, avanzan todos a la siguiente sala
        if self.puerta_abierta and self.indice_sala < len(SALAS) - 1:
            vivos = [j for j in self.jugadores.values() if j["vivo"]]
            if any(hay_colision(j["x"], j["y"], TAMANO_JUGADOR, TAMANO_JUGADOR, *RECT_PUERTA) for j in vivos):
                self.iniciar_sala(self.indice_sala + 1)

    # Arma el diccionario del estado actual listo para enviar en JSON a los clientes
    def armar_estado(self, ahora):
        return {
            "tipo": "estado",
            "estado_juego": self.estado_juego,
            "sala": self.indice_sala + 1,
            "total_salas": len(SALAS),
            "es_sala_jefe": self.indice_sala == len(SALAS) - 1,
            "oleada": self.oleada_actual,
            "total_oleadas": self.total_oleadas,
            "puerta_abierta": self.puerta_abierta,
            "paredes": SALAS[self.indice_sala],
            "jugadores": {
                id_jug: {
                    "id": id_jug,
                    "x": round(j["x"], 1),
                    "y": round(j["y"], 1),
                    "color": j["color"],
                    "vidas": j["vidas"],
                    "vivo": j["vivo"],
                    "invulnerable": ahora < j["invulnerable_hasta"],
                }
                for id_jug, j in self.jugadores.items()
            },
            "enemigos": [
                {
                    "clase": e["clase"],
                    "x": round(e["x"], 1),
                    "y": round(e["y"], 1),
                    "tamano": e["tamano"],
                    "vida": e["vida"],
                    "vida_max": e["vida_max"],
                    "es_jefe": e["es_jefe"],
                }
                for e in self.enemigos
            ],
            "balas": [
                {
                    "x": round(b["x"], 1),
                    "y": round(b["y"], 1),
                    "dueno": b["dueno"],
                }
                for b in self.balas
            ],
        }
