def play(x, y, size, color):
    half = size / 2
    points = f"{x - half * 0.7},{y - half} {x + half},{y} {x - half * 0.7},{y + half}"
    return (
        f'<polygon points="{points}" fill="{color}" stroke="{color}" '
        f'stroke-width="{size * 0.16}" stroke-linejoin="round"/>'
    )


def rect(x, y, width, height, color, radius=0, extra=""):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
        f'rx="{radius}" fill="{color}" {extra}/>'
    )


def circle(x, y, radius, color, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}" {extra}/>'


def ring(x, y, radius, color, width):
    return circle(x, y, radius, "none", f'stroke="{color}" stroke-width="{width}"')


def line(points, color, width):
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def path(data, color, extra=""):
    return f'<path d="{data}" fill="{color}" {extra}/>'


def curve(data, color, width):
    extra = f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"'
    return path(data, "none", extra)


def turn(angle, content, x=128, y=128):
    return f'<g transform="rotate({angle} {x} {y})">{content}</g>'


def scale(factor, content, x=0, y=0):
    shift_x = 128 - 128 * factor + x
    shift_y = 128 - 128 * factor + y
    return f'<g transform="translate({shift_x} {shift_y}) scale({factor})">{content}</g>'


def scissors(blade, handle):
    return (
        line("106,166 158,46", blade, 17)
        + line("150,166 98,46", blade, 17)
        + ring(90, 190, 23, handle, 17)
        + ring(166, 190, 23, handle, 17)
        + circle(128, 116, 6, handle)
    )


def bars(heights, color, width=16, gap=12, x=None, y=128):
    total = len(heights) * width + (len(heights) - 1) * gap
    left = 128 - total / 2 if x is None else x
    return "".join(
        rect(left + index * (width + gap), y - height / 2, width, height, color, width / 2)
        for index, height in enumerate(heights)
    )


def tile(first, second=None):
    if second is None:
        return rect(8, 8, 240, 240, first, 54)
    gradient = (
        '<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{first}"/>'
        f'<stop offset="1" stop-color="{second}"/></linearGradient>'
    )
    return f"<defs>{gradient}</defs>" + rect(8, 8, 240, 240, "url(#g)", 54)


def film_holes(x, color, count=5):
    step = 200 / count
    return "".join(
        rect(x, 28 + step * index + step / 2 - 11, 20, 22, color, 5)
        for index in range(count)
    )


INK = "#14161c"
WHITE = "#ffffff"
CREAM = "#fff3dc"
RED = "#f0383b"
YELLOW = "#ffc92e"
BLUE = "#2f6bff"
GREEN = "#19b67a"
PURPLE = "#6a3df0"
PINK = "#ff4f8b"
ORANGE = "#ff7a29"
TEAL = "#0fa3a3"

ICONS = [
    ("Tesoura clássica", tile(RED) + scissors(WHITE, WHITE)),
    ("Tesoura noturna", tile(INK) + turn(45, scissors(WHITE, YELLOW))),
    ("Tesoura no filme", tile(YELLOW) + rect(8, 98, 240, 60, INK) + "".join(rect(24 + 38 * i, 106, 18, 10, YELLOW, 3) + rect(24 + 38 * i, 140, 18, 10, YELLOW, 3) for i in range(6)) + scale(0.92, scissors(WHITE, RED))),
    ("Play cortado", tile(BLUE, "#123bb8") + path("M84 54 L156 98 L84 132 Z", WHITE, f'stroke="{WHITE}" stroke-width="14" stroke-linejoin="round"') + path("M84 164 L172 120 L190 132 L84 200 Z", YELLOW, f'stroke="{YELLOW}" stroke-width="14" stroke-linejoin="round"')),
    ("Linha de corte", tile(CREAM) + play(134, 128, 118, RED) + "".join(rect(30 + 34 * i, 123, 20, 10, INK, 5) for i in range(6))),
    ("Estilete", tile(ORANGE) + turn(40, path("M108 40 L148 72 L148 118 L108 118 Z", WHITE) + rect(100, 112, 56, 108, INK, 12) + rect(121, 130, 14, 50, ORANGE, 7))),
    ("Colchetes de corte", tile(INK) + line("92,60 58,60 58,196 92,196", YELLOW, 18) + line("164,60 198,60 198,196 164,196", YELLOW, 18) + play(134, 128, 62, WHITE)),
    ("Lâmina", tile(TEAL, "#075a66") + turn(-20, rect(48, 82, 160, 92, WHITE, 12) + rect(76, 121, 104, 14, "#075a66", 7) + circle(98, 128, 15, "#075a66") + circle(158, 128, 15, "#075a66"))),
    ("Quadro dividido", tile(PINK) + path("M52 60 H134 L106 196 H52 Z", WHITE) + path("M160 60 H204 V196 H132 Z", INK)),
    ("Corte diagonal", tile(INK) + path("M8 194 V62 A54 54 0 0 1 62 8 H194 Z", GREEN) + play(134, 128, 104, WHITE) + line("30,226 226,30", INK, 12)),
    ("Play vermelho", tile(RED, "#b3122b") + play(136, 128, 112, WHITE)),
    ("Play de papel", tile(CREAM) + play(144, 138, 112, "#e6cfa4") + play(134, 126, 112, ORANGE)),
    ("Play redondo", circle(128, 128, 120, PURPLE) + circle(128, 128, 84, WHITE) + play(136, 128, 70, PURPLE)),
    ("Play duplo", tile(BLUE) + play(96, 128, 96, "#a9c3ff") + play(160, 128, 96, WHITE)),
    ("Play em camadas", tile(INK) + play(108, 128, 100, RED) + play(132, 128, 100, ORANGE) + play(156, 128, 100, YELLOW)),
    ("Play contorno", tile(GREEN) + line("92,64 188,128 92,192 92,64", WHITE, 22)),
    ("Play de blocos", tile(INK) + rect(66, 54, 34, 148, PINK, 8) + rect(108, 80, 34, 96, ORANGE, 8) + rect(150, 104, 34, 48, YELLOW, 8)),
    ("Play com lápis", tile(YELLOW) + play(118, 120, 104, INK) + turn(45, rect(170, 60, 30, 104, RED, 4) + path("M170 164 H200 L185 192 Z", CREAM) + rect(170, 52, 30, 18, WHITE, 6), 185, 128)),
    ("Play janela", tile("#dfe6f5") + rect(38, 58, 180, 140, WHITE, 18) + path("M38 92 V76 A18 18 0 0 1 56 58 H200 A18 18 0 0 1 218 76 V92 Z", BLUE) + play(134, 146, 54, BLUE)),
    ("Play sol", tile("#2b1a5a", PINK) + circle(128, 128, 74, YELLOW) + play(135, 128, 60, "#2b1a5a")),
    ("Onda branca", tile(PURPLE, "#3517a0") + bars([46, 96, 150, 80, 124, 60], WHITE)),
    ("Onda no play", tile(INK) + bars([150, 122, 94, 64, 34], GREEN, 20, 12)),
    ("Onda colorida", tile(WHITE) + bars([60], RED, 22, 0, 40) + bars([120], ORANGE, 22, 0, 78) + bars([164], YELLOW, 22, 0, 116) + bars([110], GREEN, 22, 0, 154) + bars([56], BLUE, 22, 0, 192)),
    ("Alto-falante", tile(ORANGE) + path("M52 104 H86 L132 64 V192 L86 152 H52 Z", WHITE, f'stroke="{WHITE}" stroke-width="10" stroke-linejoin="round"') + curve("M160 98 Q182 128 160 158", INK, 15) + curve("M184 74 Q222 128 184 182", INK, 15)),
    ("Fones", tile(YELLOW) + curve("M58 146 V128 A70 70 0 0 1 198 128 V146", INK, 18) + rect(44, 132, 38, 70, INK, 16) + rect(174, 132, 38, 70, INK, 16) + play(134, 156, 40, RED)),
    ("Mesa de som", tile(INK) + "".join(rect(x, 52, 12, 152, "#4a4f5e", 6) + rect(x - 14, y, 40, 26, color, 8) for x, y, color in ((66, 128, RED), (122, 74, YELLOW), (178, 150, GREEN)))),
    ("Onda cortada", tile(RED) + bars([70, 130, 90], WHITE, 18, 12, 34) + bars([110, 150, 60], INK, 18, 12, 144)),
    ("Disco", tile(TEAL) + circle(128, 128, 88, INK) + ring(128, 128, 66, "#3a3f4c", 5) + ring(128, 128, 50, "#3a3f4c", 5) + circle(128, 128, 34, YELLOW) + play(132, 128, 26, INK)),
    ("Microfone", tile(PINK, "#c01d5c") + rect(96, 40, 64, 108, WHITE, 32) + curve("M70 118 A58 58 0 0 0 186 118", WHITE, 15) + line("128,178 128,212", WHITE, 15) + line("94,214 162,214", WHITE, 15)),
    ("Botão de volume", tile("#dfe6f5") + circle(128, 128, 80, INK) + circle(128, 128, 58, "#2d313d") + turn(40, rect(120, 58, 16, 46, YELLOW, 8)) + circle(58, 206, 9, RED) + circle(198, 206, 9, GREEN)),
    ("Trilhas", tile(INK) + rect(36, 60, 104, 36, RED, 10) + rect(150, 60, 70, 36, YELLOW, 10) + rect(36, 110, 62, 36, BLUE, 10) + rect(108, 110, 112, 36, GREEN, 10) + rect(36, 160, 184, 36, PURPLE, 10)),
    ("Cursor na trilha", tile(BLUE) + rect(36, 106, 184, 62, WHITE, 14) + path("M106 42 H150 V70 L128 92 L106 70 Z", YELLOW) + rect(122, 80, 12, 134, YELLOW, 6)),
    ("Dois trechos", tile(GREEN, "#0b7a56") + rect(34, 82, 88, 92, WHITE, 18) + rect(134, 82, 88, 92, INK, 18) + play(80, 128, 36, GREEN) + play(180, 128, 36, WHITE)),
    ("Peças que juntam", tile(CREAM) + rect(38, 80, 90, 96, BLUE, 14) + rect(128, 80, 90, 96, ORANGE, 14) + circle(134, 128, 21, BLUE)),
    ("Elo", tile(PURPLE) + turn(-35, rect(38, 98, 104, 60, "none", 30, f'stroke="{WHITE}" stroke-width="20"') + rect(114, 98, 104, 60, "none", 30, f'stroke="{YELLOW}" stroke-width="20"') + line("124,98 112,98", WHITE, 20))),
    ("Degraus", tile(YELLOW) + rect(38, 150, 76, 46, INK, 10) + rect(90, 104, 76, 46, RED, 10) + rect(142, 58, 76, 46, WHITE, 10)),
    ("Quadros empilhados", tile(TEAL) + rect(80, 48, 130, 92, "#8fe0dc", 14) + rect(62, 74, 130, 92, "#d5f5f3", 14) + rect(44, 102, 130, 92, WHITE, 14) + play(113, 148, 46, TEAL)),
    ("Setas de aparar", tile(INK) + rect(102, 60, 52, 136, WHITE, 12) + path("M36 128 L82 94 V162 Z", RED, f'stroke="{RED}" stroke-width="10" stroke-linejoin="round"') + path("M220 128 L174 94 V162 Z", RED, f'stroke="{RED}" stroke-width="10" stroke-linejoin="round"')),
    ("Agulha", tile(WHITE) + rect(30, 112, 90, 54, PINK, 12) + rect(136, 112, 90, 54, PURPLE, 12) + rect(122, 48, 12, 160, INK, 6) + circle(128, 52, 20, INK)),
    ("Régua de tempo", tile(ORANGE, RED) + "".join(rect(44 + 27 * i, 58, 10, 58 if i % 3 == 0 else 34, WHITE, 5) for i in range(7)) + rect(40, 138, 176, 54, INK, 14) + play(130, 165, 24, WHITE)),
    ("Claquete", tile(YELLOW) + rect(42, 112, 172, 98, INK, 14) + turn(-12, rect(42, 66, 172, 38, INK, 8) + "".join(path(f"M{62 + 46 * i} 66 h22 l-16 38 h-22 Z", WHITE) for i in range(4)), 50, 100) + play(132, 161, 42, YELLOW)),
    ("Claquete mínima", tile(RED) + rect(46, 122, 164, 82, WHITE, 14) + turn(-16, rect(46, 74, 164, 32, WHITE, 8), 54, 100)),
    ("Película", tile(INK) + film_holes(30, WHITE) + film_holes(206, WHITE) + rect(64, 34, 128, 88, ORANGE, 10) + rect(64, 134, 128, 88, BLUE, 10)),
    ("Rolo de filme", tile(CREAM) + circle(128, 128, 90, RED) + circle(128, 128, 15, CREAM) + "".join(turn(72 * i, circle(128, 76, 23, CREAM)) for i in range(5))),
    ("Câmera", tile(BLUE, PURPLE) + rect(36, 82, 124, 96, WHITE, 22) + path("M174 116 L214 90 V170 L174 144 Z", WHITE, f'stroke="{WHITE}" stroke-width="12" stroke-linejoin="round"') + circle(66, 110, 10, RED)),
    ("Letra E", tile(INK) + rect(64, 54, 34, 148, WHITE, 8) + rect(64, 54, 128, 34, RED, 8) + rect(64, 111, 96, 34, YELLOW, 8) + rect(64, 168, 128, 34, BLUE, 8)),
    ("Letra V", tile(GREEN) + line("66,66 128,188", WHITE, 34) + line("190,66 128,188", INK, 34)),
    ("Olho", tile(PURPLE, PINK) + path("M28 128 Q128 28 228 128 Q128 228 28 128 Z", WHITE) + circle(128, 128, 42, INK) + play(133, 128, 32, YELLOW)),
    ("Raio", tile(INK) + path("M146 34 L66 142 H118 L104 222 L190 108 H136 Z", YELLOW, f'stroke="{YELLOW}" stroke-width="10" stroke-linejoin="round"')),
    ("Robozinho editor", tile("#8ed0ff") + line("128,66 128,42", INK, 10) + circle(128, 38, 12, RED) + rect(44, 66, 168, 130, INK, 34) + rect(62, 84, 132, 94, WHITE, 20) + play(98, 124, 24, BLUE) + play(158, 124, 24, BLUE) + curve("M104 154 Q128 172 152 154", INK, 9)),
]


def svg(number):
    body = ICONS[number - 1][1].replace('id="g"', f'id="g{number}"')
    body = body.replace("url(#g)", f"url(#g{number})")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
        f"{body}</svg>"
    )
