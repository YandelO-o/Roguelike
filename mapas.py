# Colores bien distintos al rojo de los enemigos para los dos jugadores
COLORES_JUGADORES = {
    "1": [66, 198, 255],
    "2": [80, 220, 120],
}

# Posiciones iniciales de los jugadores al entrar a cada sala
PUNTOS_APARICION = {
    "1": (60.0, 220.0),
    "2": (60.0, 350.0),
}

# Obstaculos rectangulares [x, y, ancho, alto] de las 3 salas normales y la sala del Jefe
SALAS = [
    [
        [300, 140, 40, 120],
        [300, 360, 40, 120],
        [520, 250, 40, 130],
    ],
    [
        [240, 140, 110, 36],
        [240, 440, 110, 36],
        [470, 140, 110, 36],
        [470, 440, 110, 36],
    ],
    [
        [360, 265, 80, 90],
        [220, 140, 36, 110],
        [220, 380, 36, 110],
        [544, 140, 36, 110],
        [544, 380, 36, 110],
    ],
    [
        [230, 180, 45, 45],
        [230, 390, 45, 45],
        [525, 180, 45, 45],
        [525, 390, 45, 45],
    ],
]
