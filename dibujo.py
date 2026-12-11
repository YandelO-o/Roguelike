import pygame

from protocolo import (
    ALTO_BARRA,
    ALTO_VENTANA,
    ANCHO_VENTANA,
    MAX_VIDAS,
    RECT_PUERTA,
    TAMANO_BALA,
    TAMANO_JUGADOR,
)

# Paleta de colores usada en toda la interfaz del juego
COLOR_FONDO = (24, 24, 34)
COLOR_BARRA = (15, 15, 22)
COLOR_PARED = (72, 78, 98)
BORDE_PARED = (115, 122, 148)
PUERTA_CERRADA = (70, 50, 55)
PUERTA_ABIERTA = (55, 220, 140)
COLOR_ENEMIGO = (225, 65, 65)
COLOR_ENEMIGO_CIRCULAR = (195, 75, 225)
COLOR_JEFE = (180, 35, 75)
BORDE_JEFE = (255, 210, 70)
BALA_JUGADOR = (255, 240, 110)
BALA_ENEMIGO = (255, 100, 110)
BALA_JEFE = (255, 145, 40)
BLANCO = (255, 255, 255)
GRIS_CLARO = (185, 190, 205)
GRIS_OSCURO = (60, 62, 74)
ROJO_VIDA = (230, 55, 65)
VERDE_VICTORIA = (80, 235, 130)
ROJO_ERROR = (255, 95, 95)


# Crea y devuelve el diccionario de fuentes que usa el juego
def crear_fuentes():
    return {
        "id": pygame.font.SysFont("consolas", 16, bold=True),
        "hud": pygame.font.SysFont("consolas", 18, bold=True),
        "grande": pygame.font.SysFont("consolas", 52, bold=True),
    }


# Dibuja el fondo de la sala, las paredes rectangulares y la puerta de salida
def dibujar_sala(pantalla, datos):
    pantalla.fill(COLOR_FONDO)
    for pared in datos["paredes"]:
        rect_pared = pygame.Rect(pared[0], pared[1], pared[2], pared[3])
        pygame.draw.rect(pantalla, COLOR_PARED, rect_pared)
        pygame.draw.rect(pantalla, BORDE_PARED, rect_pared, 2)

    if not datos["es_sala_jefe"]:
        rect_puerta = pygame.Rect(*RECT_PUERTA)
        color_puerta = PUERTA_ABIERTA if datos["puerta_abierta"] else PUERTA_CERRADA
        pygame.draw.rect(pantalla, color_puerta, rect_puerta)
        pygame.draw.rect(pantalla, BLANCO if datos["puerta_abierta"] else BORDE_PARED, rect_puerta, 2)


# Dibuja enemigos basicos (cuadrados), circulares (circulos) y al Jefe con sus barras de vida
def dibujar_enemigos(pantalla, enemigos):
    for enemigo in enemigos:
        clase = enemigo.get("clase", "jefe" if enemigo["es_jefe"] else "basico")
        if clase == "jefe":
            rect_jefe = pygame.Rect(enemigo["x"], enemigo["y"], enemigo["tamano"], enemigo["tamano"])
            pygame.draw.rect(pantalla, COLOR_JEFE, rect_jefe)
            pygame.draw.rect(pantalla, BORDE_JEFE, rect_jefe, 4)

            # Barra grande de vida del Jefe en la parte superior de la arena
            barra_ancho = 320
            barra_x = (ANCHO_VENTANA - barra_ancho) // 2
            barra_y = ALTO_BARRA + 10
            pygame.draw.rect(pantalla, GRIS_OSCURO, (barra_x, barra_y, barra_ancho, 16))
            relleno = int(barra_ancho * (enemigo["vida"] / max(1, enemigo["vida_max"])))
            pygame.draw.rect(pantalla, COLOR_JEFE, (barra_x, barra_y, relleno, 16))
            pygame.draw.rect(pantalla, BORDE_JEFE, (barra_x, barra_y, barra_ancho, 16), 2)
        elif clase == "circular":
            radio = int(enemigo["tamano"] // 2)
            centro = (int(enemigo["x"] + radio), int(enemigo["y"] + radio))
            pygame.draw.circle(pantalla, COLOR_ENEMIGO_CIRCULAR, centro, radio)
            pygame.draw.circle(pantalla, BLANCO, centro, radio, 2)
            relleno = int(enemigo["tamano"] * (enemigo["vida"] / max(1, enemigo["vida_max"])))
            pygame.draw.rect(pantalla, GRIS_OSCURO, (enemigo["x"], enemigo["y"] - 8, enemigo["tamano"], 5))
            pygame.draw.rect(pantalla, VERDE_VICTORIA, (enemigo["x"], enemigo["y"] - 8, relleno, 5))
        else:
            rect_enemigo = pygame.Rect(enemigo["x"], enemigo["y"], enemigo["tamano"], enemigo["tamano"])
            pygame.draw.rect(pantalla, COLOR_ENEMIGO, rect_enemigo)
            pygame.draw.rect(pantalla, BLANCO, rect_enemigo, 1)
            relleno = int(enemigo["tamano"] * (enemigo["vida"] / max(1, enemigo["vida_max"])))
            pygame.draw.rect(pantalla, GRIS_OSCURO, (enemigo["x"], enemigo["y"] - 8, enemigo["tamano"], 5))
            pygame.draw.rect(pantalla, VERDE_VICTORIA, (enemigo["x"], enemigo["y"] - 8, relleno, 5))


# Dibuja los proyectiles de los jugadores, enemigos comunes y Jefe
def dibujar_balas(pantalla, balas):
    for bala in balas:
        rect_bala = pygame.Rect(bala["x"], bala["y"], TAMANO_BALA, TAMANO_BALA)
        if bala["dueno"] == "jugador":
            pygame.draw.rect(pantalla, BALA_JUGADOR, rect_bala)
        elif bala["dueno"] == "jefe":
            pygame.draw.rect(pantalla, BALA_JEFE, rect_bala)
            pygame.draw.rect(pantalla, BLANCO, rect_bala, 1)
        else:
            pygame.draw.rect(pantalla, BALA_ENEMIGO, rect_bala)
            pygame.draw.rect(pantalla, BLANCO, rect_bala, 1)


# Dibuja los jugadores vivos con su ID arriba y parpadeo si estan invulnerables
def dibujar_jugadores(pantalla, fuente_id, jugadores, id_local, ahora_ms):
    orden_ids = [id_jug for id_jug in jugadores if id_jug != id_local]
    if id_local in jugadores:
        orden_ids.append(id_local)

    parpadeo = (ahora_ms // 90) % 2 == 0
    for id_jug in orden_ids:
        jugador = jugadores[id_jug]
        if not jugador["vivo"] or (jugador["invulnerable"] and not parpadeo):
            continue

        rect_jug = pygame.Rect(jugador["x"], jugador["y"], TAMANO_JUGADOR, TAMANO_JUGADOR)
        es_propio = (id_jug == id_local)
        pygame.draw.rect(pantalla, tuple(jugador["color"]), rect_jug)

        if es_propio:
            pygame.draw.rect(pantalla, BLANCO, rect_jug, 3)
            texto_id = fuente_id.render(f"ID {id_jug}", True, BLANCO)
        else:
            texto_id = fuente_id.render(f"ID {id_jug}", True, GRIS_CLARO)

        pantalla.blit(texto_id, texto_id.get_rect(centerx=rect_jug.centerx, bottom=rect_jug.top - 4))


# Dibuja la barra superior con las vidas de cada jugador y el progreso de sala/oleada
def dibujar_hud(pantalla, fuente_hud, datos):
    pygame.draw.rect(pantalla, COLOR_BARRA, (0, 0, ANCHO_VENTANA, ALTO_BARRA))
    pygame.draw.line(pantalla, BORDE_PARED, (0, ALTO_BARRA - 1), (ANCHO_VENTANA, ALTO_BARRA - 1), 2)

    posicion_x = 14
    for id_jug in sorted(datos["jugadores"].keys()):
        jugador = datos["jugadores"][id_jug]
        etiqueta = fuente_hud.render(f"J{id_jug}:", True, tuple(jugador["color"]))
        pantalla.blit(etiqueta, (posicion_x, 14))
        posicion_x += etiqueta.get_width() + 6

        for i in range(MAX_VIDAS):
            cuadro = pygame.Rect(posicion_x + i * 20, 15, 14, 16)
            if i < jugador["vidas"]:
                pygame.draw.rect(pantalla, ROJO_VIDA, cuadro)
                pygame.draw.rect(pantalla, BLANCO, cuadro, 1)
            else:
                pygame.draw.rect(pantalla, GRIS_OSCURO, cuadro)
                pygame.draw.rect(pantalla, GRIS_CLARO, cuadro, 1)
        posicion_x += MAX_VIDAS * 20 + 20

    if datos["es_sala_jefe"]:
        info = f"Sala {datos['sala']}/{datos['total_salas']} | JEFE FINAL"
        color_info = BORDE_JEFE
    elif datos["puerta_abierta"]:
        info = f"Sala {datos['sala']}/{datos['total_salas']} | PUERTA ABIERTA ->"
        color_info = PUERTA_ABIERTA
    else:
        info = f"Sala {datos['sala']}/{datos['total_salas']} | Oleada {datos['oleada']}/{datos['total_oleadas']}"
        color_info = GRIS_CLARO

    texto_info = fuente_hud.render(info, True, color_info)
    pantalla.blit(texto_info, (ANCHO_VENTANA - texto_info.get_width() - 14, 14))


# Dibuja la pantalla semitransparente de Victoria o Derrota con opcion de reiniciar
def dibujar_pantalla_fin(pantalla, fuente_grande, fuente_hud, estado_juego):
    capa = pygame.Surface((ANCHO_VENTANA, ALTO_VENTANA), pygame.SRCALPHA)
    capa.fill((10, 10, 16, 185))
    pantalla.blit(capa, (0, 0))

    if estado_juego == "victoria":
        titulo = fuente_grande.render("VICTORIA!", True, VERDE_VICTORIA)
        subtitulo = fuente_hud.render("Derrotaron al Jefe Final y completaron la mazmorra.", True, BLANCO)
    else:
        titulo = fuente_grande.render("GAME OVER", True, ROJO_ERROR)
        subtitulo = fuente_hud.render("No quedaron jugadores vivos.", True, BLANCO)

    ayuda = fuente_hud.render("Presiona R para reiniciar la partida  |  ESC para salir", True, GRIS_CLARO)
    pantalla.blit(titulo, titulo.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA // 2 - 45)))
    pantalla.blit(subtitulo, subtitulo.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA // 2 + 10)))
    pantalla.blit(ayuda, ayuda.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA // 2 + 50)))


# Dibuja un frame completo llamando a cada capa visual en orden
def dibujar_juego(pantalla, fuentes, datos, id_local, conectado, texto_error, ahora_ms):
    dibujar_sala(pantalla, datos)
    dibujar_enemigos(pantalla, datos["enemigos"])
    dibujar_balas(pantalla, datos["balas"])
    dibujar_jugadores(pantalla, fuentes["id"], datos["jugadores"], id_local, ahora_ms)
    dibujar_hud(pantalla, fuentes["hud"], datos)

    yo = datos["jugadores"].get(id_local)
    if conectado and datos["estado_juego"] == "jugando" and yo and not yo["vivo"]:
        aviso = fuentes["hud"].render("MORISTE - Modo espectador esperando a tu companero...", True, ROJO_ERROR)
        pantalla.blit(aviso, aviso.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA - 24)))

    if not conectado:
        mensaje_err = texto_error if texto_error else "Desconectado del servidor (ESC para salir)"
        aviso = fuentes["hud"].render(mensaje_err, True, ROJO_ERROR)
        pantalla.blit(aviso, aviso.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA // 2)))
    elif datos["estado_juego"] in ("victoria", "derrota"):
        dibujar_pantalla_fin(pantalla, fuentes["grande"], fuentes["hud"], datos["estado_juego"])
