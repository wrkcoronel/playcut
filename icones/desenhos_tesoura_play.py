import math

from desenhos import (
    BLUE, CREAM, GREEN, INK, ORANGE, PINK, PURPLE, RED, TEAL, WHITE, YELLOW,
    circle, film_holes, line, rect, ring, tile, turn,
)

TRIANGLE = ((74, 52), (206, 128), (74, 204))
SKETCH_PLAY = "M240 532 C250 590 270 650 292 760 L522 583 C430 584 340 575 240 532 Z"
SKETCH_SCISSORS = (
    "M320 559 C370 510 410 450 447 416 C425 460 400 510 387 568 "
    "M285 725 L507 410 C480 480 450 550 430 620 C415 680 435 750 412 786 "
    "C385 825 350 832 328 820 C300 804 295 770 293 735 "
    "M273 678 C200 670 150 700 148 742 C150 790 185 808 215 805 "
    "C262 797 266 764 293 745"
)
SKETCH_HOLES = (
    "M273 732 A34 22 0 1 1 205 732 A34 22 0 1 1 273 732 Z "
    "M411 738 A31 37 0 1 1 349 738 A31 37 0 1 1 411 738 Z"
)


def polygon(points, color, rounding=14):
    text = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (
        f'<polygon points="{text}" fill="{color}" stroke="{color}" '
        f'stroke-width="{rounding}" stroke-linejoin="round"/>'
    )


def outline(points, color, width=12):
    text = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (
        f'<polygon points="{text}" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-linejoin="round"/>'
    )


def moved(points, x, y):
    return [(point_x + x, point_y + y) for point_x, point_y in points]


def resized(points, factor):
    return [(128 + (x - 128) * factor, 128 + (y - 128) * factor) for x, y in points]


def halves(points, angle, gap, center=(116, 128)):
    direction = (math.sin(math.radians(angle)), -math.cos(math.radians(angle)))
    normal = (-direction[1], direction[0])
    pieces = []
    for side in (-1, 1):
        piece = []
        for index, start in enumerate(points):
            end = points[(index + 1) % len(points)]
            start_side = _distance(start, center, normal) * side
            end_side = _distance(end, center, normal) * side
            if start_side >= 0:
                piece.append(start)
            if start_side * end_side < 0:
                ratio = start_side / (start_side - end_side)
                piece.append(tuple(a + (b - a) * ratio for a, b in zip(start, end)))
        shift = side * gap / 2
        pieces.append(moved(piece, normal[0] * shift, normal[1] * shift))
    return pieces


def _distance(point, center, normal):
    return (point[0] - center[0]) * normal[0] + (point[1] - center[1]) * normal[1]


def ring_x(opening):
    return -max(0, 29 - 60 * math.sin(math.radians(opening)))


def ring_center(side, x, y, angle, size, opening):
    local_x, local_y = ring_x(opening) * side, 60
    turn_angle = math.radians(angle + side * opening)
    turned_x = local_x * math.cos(turn_angle) - local_y * math.sin(turn_angle)
    turned_y = local_x * math.sin(turn_angle) + local_y * math.cos(turn_angle)
    return x + turned_x * size, y + turned_y * size


def eyes(*placement):
    content = ""
    for side in (1, -1):
        x, y = ring_center(side, *placement)
        content += circle(x, y, 13, WHITE) + circle(x + 3, y - 4, 6, INK)
    return content


def arm(side, opening, blade, handle, extra=0, parts="all"):
    blade_path = "M-9 16 L-9 -40 L3 -122 Q9 -90 9 -40 L9 16 Z"
    stroke = f'stroke="{blade}" stroke-width="{4 + extra}" stroke-linejoin="round"'
    mirrored = f"scale({side} 1)"
    ring_shape = (
        f'<ellipse cx="{ring_x(opening):.1f}" cy="60" rx="21" ry="26" fill="none" '
        f'stroke="{handle}" stroke-width="{14 + extra}"/>'
    )
    shank = line(f"0,10 {ring_x(opening) * 0.55:.1f},34", handle, 14 + extra)
    pieces = {
        "blade": f'<path d="{blade_path}" fill="{blade}" {stroke}/>',
        "handle": shank + ring_shape,
    }
    content = pieces["handle"] + pieces["blade"] if parts == "all" else pieces[parts]
    return f'<g transform="rotate({side * opening}) {mirrored}">{content}</g>'


def scissors(x, y, angle, size, blade, handle, opening=17, halo=None, pivot=None):
    content = ""
    if halo:
        content += "".join(arm(side, opening, halo, halo, 16) for side in (1, -1))
    content += arm(1, opening, blade, handle) + arm(-1, opening, blade, handle)
    content += circle(0, 0, 5, pivot or handle)
    return f'<g transform="translate({x} {y}) rotate({angle}) scale({size})">{content}</g>'


def single_arm(side, x, y, angle, size, blade, handle, opening=17, halo=None):
    content = arm(side, opening, halo, halo, 16) if halo else ""
    content += arm(side, opening, blade, handle)
    return f'<g transform="translate({x} {y}) rotate({angle}) scale({size})">{content}</g>'


def sketch(play, blade, width=13, play_fill="none", holes=None, factor=0.5, x=0, y=0):
    def stroke(color):
        return (
            f'stroke="{color}" stroke-width="{width / factor}" '
            'stroke-linecap="round" stroke-linejoin="round"'
        )

    left = 128 - 336 * factor + x
    top = 128 - 618 * factor + y
    return (
        f'<g transform="translate({left} {top}) scale({factor})">'
        f'<path d="{SKETCH_PLAY}" fill="{play_fill}" {stroke(play)}/>'
        f'<path d="{SKETCH_SCISSORS}" fill="none" {stroke(blade)}/>'
        f'<path d="{SKETCH_HOLES}" fill="none" {stroke(holes or blade)}/></g>'
    )


def glow(content_for, color, core=WHITE):
    layers = ((30, 0.13), (20, 0.25), (11, 1))
    glowing = "".join(
        f'<g opacity="{opacity}">{content_for(color, width)}</g>'
        for width, opacity in layers
    )
    return glowing + content_for(core, 4)


def dashes(x1, y1, x2, y2, color, width=8, count=6):
    parts = []
    for index in range(count):
        start = index / count
        end = start + 0.55 / count
        points = " ".join(
            f"{x1 + (x2 - x1) * t:.1f},{y1 + (y2 - y1) * t:.1f}" for t in (start, end)
        )
        parts.append(line(points, color, width))
    return "".join(parts)


def split_play(angle, gap, first, second, points=TRIANGLE, center=(116, 128), rounding=14):
    one, two = halves(points, angle, gap, center)
    return polygon(one, first, rounding) + polygon(two, second, rounding)


def woven(play, x, y, angle, size, blade, handle, halo=None, opening=17):
    behind = single_arm(-1, x, y, angle, size, blade, handle, opening)
    front = single_arm(1, x, y, angle, size, blade, handle, opening, halo)
    return behind + play + front + circle(x, y, 5, halo or INK)


GRID = "".join(
    line(f"{position},14 {position},242", "#4f86d8", 1.5)
    + line(f"14,{position} 242,{position}", "#4f86d8", 1.5)
    for position in range(40, 240, 22)
)
FREE = resized(TRIANGLE, 1.32)
SMALL = resized(TRIANGLE, 0.86)
UP = moved(resized(TRIANGLE, 0.92), 6, -8)

FAITHFUL = [
    ("Rascunho limpo", tile("#000000") + sketch(WHITE, WHITE, 9)),
    ("Play cheio", tile(INK) + sketch(RED, WHITE, 10, RED)),
    ("Traço bicolor", tile(INK) + sketch(YELLOW, WHITE, 11)),
    ("Tinta no papel", tile(CREAM) + sketch(INK, RED, 10)),
    ("Neon", tile("#0d0720") + glow(lambda color, width: sketch(color, color, width), PINK)),
    ("Planta técnica", tile("#1d56b0") + GRID + sketch(WHITE, YELLOW, 7)),
    ("Marcador grosso", tile(YELLOW) + sketch(INK, INK, 16)),
    ("Impressão deslocada", tile(CREAM) + sketch("#ff9db8", "#ff9db8", 10, "#ff9db8", x=7, y=6) + sketch(BLUE, INK, 9)),
    ("Adesivo", sketch(WHITE, WHITE, 34, WHITE, factor=0.52) + sketch(RED, INK, 10, RED, factor=0.52)),
    ("Giz verde", tile("#17614a") + sketch("#ffe28a", WHITE, 9, "#2c7a61")),
]

PASSING = [
    ("Diagonal na frente", tile(RED) + polygon(UP, WHITE) + scissors(108, 156, 38, 0.92, INK, INK, halo=WHITE)),
    ("Lâminas entrelaçadas", tile(INK) + woven(polygon(UP, YELLOW), 108, 158, 38, 0.92, WHITE, RED, INK)),
    ("Tesoura atrás", tile(BLUE) + scissors(106, 152, 38, 1.02, WHITE, YELLOW, 24) + polygon(moved(resized(TRIANGLE, 0.62), 16, -14), "#0c1f5c")),
    ("De baixo para cima", tile(GREEN) + polygon(moved(SMALL, 6, -10), WHITE) + scissors(120, 150, 0, 0.84, INK, INK, halo=WHITE)),
    ("Mordida lateral", tile(ORANGE) + polygon(moved(SMALL, 26, 0), WHITE) + scissors(92, 128, 90, 0.86, INK, INK, 24, halo=ORANGE)),
    ("Vindo de cima", tile(PURPLE) + polygon(moved(SMALL, 0, 16), WHITE) + scissors(142, 92, 205, 0.84, YELLOW, YELLOW, halo=PURPLE)),
    ("Bem aberta", tile(CREAM) + polygon(moved(resized(TRIANGLE, 0.74), 18, -26), RED) + scissors(104, 160, 38, 0.98, INK, INK, 33)),
    ("Quase fechada", tile(TEAL) + polygon(UP, WHITE) + scissors(110, 156, 40, 0.94, "#083f45", YELLOW, 9, halo=WHITE)),
    ("Cabos grandes", tile(PINK) + polygon(moved(SMALL, 14, -16), WHITE) + scissors(106, 138, 42, 0.96, INK, INK, 25, halo=PINK)),
    ("Bico do play", tile(INK) + polygon(moved(SMALL, -14, 0), GREEN) + scissors(172, 162, -12, 0.86, WHITE, WHITE, halo=INK)),
]

SPLIT = [
    ("Cortado no meio", tile(INK) + split_play(38, 34, RED, RED, UP, (122, 128)) + scissors(104, 160, 38, 0.84, WHITE, WHITE, 7)),
    ("Duas cores", tile(WHITE) + split_play(38, 30, BLUE, ORANGE, UP, (122, 128)) + scissors(104, 160, 38, 0.84, INK, INK, 7)),
    ("Metade cortada", tile(YELLOW) + polygon(halves(UP, 38, 36, (122, 128))[0], INK) + outline(halves(UP, 38, 36, (122, 128))[1], INK, 9) + scissors(104, 160, 38, 0.84, RED, RED, 7)),
    ("Pedaço caindo", tile(BLUE) + polygon(halves(UP, 38, 22, (112, 128))[0], WHITE) + turn(16, polygon(halves(UP, 38, 40, (112, 128))[1], YELLOW), 160, 150) + scissors(98, 164, 34, 0.84, INK, INK, 9)),
    ("Corte vertical", tile(PURPLE) + split_play(0, 36, WHITE, "#c9b8ff", moved(SMALL, 0, -10), (112, 128)) + scissors(112, 166, 0, 0.86, YELLOW, YELLOW, 7)),
    ("Corte horizontal", tile(GREEN) + split_play(90, 34, WHITE, "#0a4d38", moved(SMALL, 18, 0), (116, 128)) + scissors(82, 128, 90, 0.86, INK, INK, 7)),
    ("Corte começando", tile(RED) + polygon(moved(SMALL, 20, -8), WHITE) + line("98,172 128,132", RED, 14) + scissors(82, 184, 38, 0.62, INK, INK, 15, halo=RED) + dashes(132, 124, 178, 62, RED, 7, 4)),
    ("Papel dobrado", tile(TEAL) + polygon(halves(UP, 38, 20, (122, 128))[0], WHITE) + polygon(moved(halves(UP, 38, 20, (122, 128))[1], 12, 12), "#0a5560") + polygon(halves(UP, 38, 34, (122, 128))[1], "#bff0ea") + scissors(104, 162, 38, 0.82, INK, INK, 7)),
    ("Três fatias", tile(INK) + polygon(halves(UP, 38, 24, (100, 128))[0], RED) + polygon(halves(halves(UP, 38, 24, (100, 128))[1], 38, 24, (150, 128))[0], ORANGE) + polygon(halves(halves(UP, 38, 24, (100, 128))[1], 38, 24, (150, 128))[1], YELLOW) + scissors(84, 166, 38, 0.8, WHITE, WHITE, 6)),
    ("Quadro a quadro", tile(ORANGE) + split_play(38, 40, INK, WHITE, UP, (122, 128)) + dashes(110, 150, 184, 54, "#ffd9bd", 7, 5) + scissors(90, 176, 38, 0.6, WHITE, INK, 15)),
]

CUTOUT = [
    ("Recorte no play", polygon(FREE, RED, 26) + scissors(100, 152, 40, 0.82, WHITE, WHITE, 13)),
    ("Recorte escuro", tile(YELLOW) + polygon(resized(TRIANGLE, 1.06), INK) + scissors(119, 136, 50, 0.54, YELLOW, YELLOW, 15)),
    ("Play como cabo", tile(INK) + scissors(118, 144, 38, 0.98, WHITE, WHITE, 20) + polygon(moved(resized(TRIANGLE, 0.15), ring_center(1, 118, 144, 38, 0.98, 20)[0] - 124, ring_center(1, 118, 144, 38, 0.98, 20)[1] - 128), RED, 6)),
    ("Lâminas viram play", tile(BLUE) + line("68,98 100,120", YELLOW, 15) + line("68,158 100,136", YELLOW, 15) + split_play(90, 30, WHITE, WHITE, moved(resized(TRIANGLE, 0.76), 28, 0), (116, 128)) + ring(54, 86, 22, YELLOW, 14) + ring(54, 170, 22, YELLOW, 14)),
    ("Traço único", tile(GREEN) + outline(UP, WHITE, 13) + scissors(108, 158, 38, 0.86, WHITE, WHITE, 14, halo=GREEN)),
    ("Só contorno fino", tile(WHITE) + outline(UP, INK, 7) + scissors(108, 158, 38, 0.88, RED, RED, 12, halo=WHITE)),
    ("Meio a meio", tile(WHITE) + '<path d="M8 194 V62 A54 54 0 0 1 62 8 H194 A54 54 0 0 1 232.2 23.8 L23.8 232.2 A54 54 0 0 1 8 194 Z" fill="#14161c"/>' + split_play(45, 0, WHITE, INK, UP, (128, 128), 6) + scissors(92, 164, 45, 0.72, RED, RED, 13)),
    ("Redondo", circle(128, 128, 120, PURPLE) + polygon(resized(UP, 0.94), WHITE) + scissors(108, 154, 38, 0.84, PURPLE, PURPLE, 13, halo=WHITE)),
    ("Play solto", polygon(FREE, BLUE, 26) + scissors(98, 160, 40, 0.84, INK, YELLOW, 14, halo=WHITE)),
    ("Sombra longa", tile("#ff5a5f") + "".join(polygon(moved(UP, step, step), "#d43f49") for step in range(3, 28, 3)) + polygon(UP, WHITE) + scissors(108, 156, 38, 0.88, INK, INK, 14)),
]

CHARACTER = [
    ("Play de película", tile(INK) + film_holes(22, "#5a6072") + film_holes(214, "#5a6072") + split_play(38, 26, ORANGE, YELLOW, resized(UP, 0.82), (124, 128)) + scissors(110, 158, 38, 0.74, WHITE, WHITE, 7)),
    ("Cortando a trilha", tile(PURPLE) + rect(8, 168, 240, 44, "#3b1f9e") + rect(8, 176, 112, 28, PINK, 6) + rect(134, 176, 114, 28, YELLOW, 6) + polygon(moved(resized(TRIANGLE, 0.68), 14, -36), WHITE) + scissors(120, 138, 34, 0.7, INK, INK, 14, halo=PURPLE)),
    ("Tesoura feliz", tile("#8ed0ff") + polygon(moved(resized(TRIANGLE, 0.76), 18, -20), RED) + scissors(108, 140, 34, 0.98, WHITE, INK, 21, halo="#8ed0ff") + eyes(108, 140, 34, 0.98, 21)),
    ("Play em relevo", tile("#2c3040") + polygon(moved(UP, 0, 12), "#a3231f") + polygon(UP, RED) + scissors(108, 166, 38, 0.88, "#8c93a6", "#8c93a6", 14) + scissors(108, 156, 38, 0.88, WHITE, WHITE, 14, pivot=INK)),
    ("Pôr do sol", tile("#2b1a5a", PINK) + circle(134, 118, 78, YELLOW) + polygon(resized(UP, 0.66), "#2b1a5a") + scissors(104, 162, 38, 0.9, WHITE, WHITE, 13, halo="#a5347a")),
    ("Onda sonora", tile(TEAL) + "".join(rect(72 + 26 * index, 116 - height / 2, 17, height, WHITE, 8) for index, height in enumerate((152, 124, 96, 66, 34))) + scissors(98, 164, 38, 0.72, INK, YELLOW, 14, halo=TEAL)),
    ("Vidro", tile("#5b3df5", "#17c3d9") + polygon(UP, WHITE).replace("<polygon", '<polygon opacity="0.4"') + scissors(108, 156, 38, 0.92, WHITE, WHITE, 15, pivot="#3a6fe0")),
    ("Etiqueta de costura", tile("#b3122b") + rect(24, 24, 208, 208, "none", 40, 'stroke="#ffd9bd" stroke-width="5" stroke-dasharray="14 10"') + polygon(resized(UP, 0.8), CREAM) + scissors(112, 152, 38, 0.76, INK, INK, 14, halo=CREAM)),
    ("Botão de tocador", tile("#e9edf5") + circle(128, 134, 92, "#c3cad8") + circle(128, 126, 92, WHITE) + polygon(resized(UP, 0.72), BLUE) + scissors(112, 150, 38, 0.74, INK, INK, 14, halo=WHITE)),
    ("Faísca do corte", tile(INK) + split_play(38, 30, BLUE, "#7aa2ff", UP, (122, 128)) + scissors(104, 160, 38, 0.84, WHITE, WHITE, 7) + line("204,42 214,30", YELLOW, 8) + line("212,62 230,60", YELLOW, 8) + line("180,34 180,20", YELLOW, 8)),
]

ICONS = FAITHFUL + PASSING + SPLIT + CUTOUT + CHARACTER
GROUPS = (
    "Fiel ao rascunho",
    "Tesoura passando pelo play",
    "Play partido",
    "Recorte e formas simples",
    "Com personalidade",
)


SMALL_VERSIONS = {4: tile(CREAM) + sketch(INK, RED, 17, factor=0.53)}


def svg(number, is_small=False):
    drawing = ICONS[number - 1][1]
    if is_small:
        drawing = SMALL_VERSIONS.get(number, drawing)
    body = drawing.replace('id="g"', f'id="t{number}"')
    body = body.replace("url(#g)", f"url(#t{number})")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
        f"{body}</svg>"
    )
