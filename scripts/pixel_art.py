"""主页共用的像素字体、边框和装饰；全部是本地 SVG，不依赖外部字体。"""

from html import escape

WIDTH = 840
BG = "#171626"
SURFACE = "#211e35"
BORDER = "#49405f"
INK = "#f0ecdf"
MUTED = "#aaa2bd"
MINT = "#a4e8b0"
LAVENDER = "#c3a6ef"
AMBER = "#f2cf8c"
PINK = "#f2a5ba"
FONT = '"Cascadia Mono","SFMono-Regular",Consolas,"Microsoft YaHei",monospace'

# 5 × 7 位图字形。把连续的像素写成路径，GitHub 图片代理也能稳定显示。
GLYPHS = {
    "A": "01110/10001/10001/11111/10001/10001/10001",
    "B": "11110/10001/10001/11110/10001/10001/11110",
    "C": "01111/10000/10000/10000/10000/10000/01111",
    "D": "11110/10001/10001/10001/10001/10001/11110",
    "E": "11111/10000/10000/11110/10000/10000/11111",
    "F": "11111/10000/10000/11110/10000/10000/10000",
    "G": "01111/10000/10000/10111/10001/10001/01111",
    "H": "10001/10001/10001/11111/10001/10001/10001",
    "I": "11111/00100/00100/00100/00100/00100/11111",
    "J": "00111/00010/00010/00010/10010/10010/01100",
    "K": "10001/10010/10100/11000/10100/10010/10001",
    "L": "10000/10000/10000/10000/10000/10000/11111",
    "M": "10001/11011/10101/10101/10001/10001/10001",
    "N": "10001/11001/10101/10011/10001/10001/10001",
    "O": "01110/10001/10001/10001/10001/10001/01110",
    "P": "11110/10001/10001/11110/10000/10000/10000",
    "Q": "01110/10001/10001/10001/10101/10010/01101",
    "R": "11110/10001/10001/11110/10100/10010/10001",
    "S": "01111/10000/10000/01110/00001/00001/11110",
    "T": "11111/00100/00100/00100/00100/00100/00100",
    "U": "10001/10001/10001/10001/10001/10001/01110",
    "V": "10001/10001/10001/10001/10001/01010/00100",
    "W": "10001/10001/10001/10101/10101/10101/01010",
    "X": "10001/10001/01010/00100/01010/10001/10001",
    "Y": "10001/10001/01010/00100/00100/00100/00100",
    "Z": "11111/00001/00010/00100/01000/10000/11111",
    "0": "01110/10001/10011/10101/11001/10001/01110",
    "1": "00100/01100/00100/00100/00100/00100/01110",
    "2": "01110/10001/00001/00010/00100/01000/11111",
    "3": "11110/00001/00001/01110/00001/00001/11110",
    "4": "00010/00110/01010/10010/11111/00010/00010",
    "5": "11111/10000/10000/11110/00001/00001/11110",
    "6": "01110/10000/10000/11110/10001/10001/01110",
    "7": "11111/00001/00010/00100/01000/01000/01000",
    "8": "01110/10001/10001/01110/10001/10001/01110",
    "9": "01110/10001/10001/01111/00001/00001/01110",
    "/": "00001/00001/00010/00100/01000/10000/10000",
    "-": "00000/00000/00000/11111/00000/00000/00000",
    ".": "00000/00000/00000/00000/00000/00110/00110",
    ":": "00000/00110/00110/00000/00110/00110/00000",
    ">": "10000/01000/00100/00010/00100/01000/10000",
    "_": "00000/00000/00000/00000/00000/00000/11111",
    "+": "00000/00100/00100/11111/00100/00100/00000",
    " ": "00000/00000/00000/00000/00000/00000/00000",
}


def pixel_text(label, x, y, scale=2, color=INK):
    paths = []
    for index, char in enumerate(label.upper()):
        for row, bits in enumerate(GLYPHS[char].split("/")):
            col = 0
            while col < len(bits):
                if bits[col] == "0":
                    col += 1
                    continue
                start = col
                while col < len(bits) and bits[col] == "1":
                    col += 1
                px, py = x + (index * 6 + start) * scale, y + row * scale
                paths.append(f"M{px} {py}h{(col - start) * scale}v{scale}h-{(col - start) * scale}z")
    return f'<path fill="{color}" d="{"".join(paths)}"/>'


def text(label, x, y, size=14, color=INK, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>'
    )


def rect(x, y, width, height, color):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}"/>'


def stepped_path(x, y, width, height, corner=4):
    return (
        f"M{x + corner} {y}H{x + width - corner}V{y + corner}H{x + width}"
        f"V{y + height - corner}H{x + width - corner}V{y + height}H{x + corner}"
        f"V{y + height - corner}H{x}V{y + corner}H{x + corner}Z"
    )


def pixel_box(x, y, width, height, fill=SURFACE, border=BORDER, inset=2):
    return (
        f'<path d="{stepped_path(x, y, width, height)}" fill="{border}"/>'
        f'<path d="{stepped_path(x + inset, y + inset, width - inset * 2, height - inset * 2, 2)}" fill="{fill}"/>'
    )


def sprite(rows, x, y, scale, palette):
    paths = {key: [] for key in palette}
    for row, line in enumerate(rows):
        for col, char in enumerate(line):
            if char in paths:
                paths[char].append(f"M{x + col * scale} {y + row * scale}h{scale}v{scale}h-{scale}z")
    return "".join(f'<path fill="{palette[key]}" d="{"".join(parts)}"/>' for key, parts in paths.items() if parts)


HEART = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
STAR = ["...#...", "...#...", "..###..", "#######", "..###..", "...#...", "...#..."]
CAT = [
    "..##........##..",
    "..#w#......#w#..",
    "..#pw#....#wp#..",
    "..#www####www#..",
    ".#wwwwwwwwwwww#.",
    ".#wwwwwsswwwww#.",
    "#wwwwwwsswwwwww#",
    "#www#wwwwww#www#",
    "#wwwawwwwwwawww#",
    "#ppwww#ww#wwwpp#",
    "#wwwwww##wwwwww#",
    ".#wwwwwwwwwwww#.",
    "..#wwwwwwwwww#..",
    "...##########...",
]


def svg_head(height, title, description, accent=MINT, width=WIDTH):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" shape-rendering="crispEdges">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(description)}</desc>',
        f'<style>text{{font-family:{FONT}}}</style>',
        '<defs><pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><rect x="0" y="0" width="2" height="2" fill="#2b263f"/></pattern></defs>',
        pixel_box(0, 0, width, height, BG, BORDER, 4),
        f'<path d="{stepped_path(8, 8, width - 16, height - 16)}" fill="url(#grid)"/>',
        rect(24, 0, 56, 4, accent),
        rect(width - 80, height - 4, 56, 4, accent),
    ]


def section_heading(number, label, subtitle, accent=MINT):
    return [
        pixel_box(28, 28, 40, 36, BG, accent),
        pixel_text(number, 37, 39, 2, accent),
        pixel_text(label, 84, 30, 2, INK),
        text(subtitle, 84, 65, 13, MUTED),
        rect(28, 82, WIDTH - 56, 2, BORDER),
        rect(28, 82, 64, 2, accent),
    ]


def banner_svg():
    out = svg_head(280, "白描 · Lianzy-Baimiao", "像素猫、复古电脑与白描的开发者主页。")
    out += [
        pixel_text("PLAYER 01", 36, 32, 2, MINT),
        sprite(HEART, 158, 32, 2, {"#": PINK}),
        sprite(HEART, 178, 32, 2, {"#": PINK}),
        sprite(HEART, 198, 32, 2, {"#": PINK}),
        pixel_text("LIANZY", 39, 77, 6, "#3b324f"),
        pixel_text("LIANZY", 36, 74, 6, INK),
        pixel_text("BAIMIAO", 39, 133, 6, "#2c453e"),
        pixel_text("BAIMIAO", 36, 130, 6, MINT),
        text("白描 / 一点灵感，一点代码。", 36, 204, 16, INK),
        pixel_text("SMALL TOOLS / BIG IDEAS.", 36, 232, 1, MUTED),
        sprite(STAR, 454, 52, 3, {"#": AMBER}),
        sprite(STAR, 772, 32, 2, {"#": LAVENDER}),
        sprite(STAR, 480, 210, 2, {"#": LAVENDER}),
        pixel_box(520, 62, 268, 166, "#100f1d", LAVENDER, 4),
        rect(532, 74, 244, 12, SURFACE),
        rect(538, 78, 4, 4, PINK),
        rect(548, 78, 4, 4, AMBER),
        rect(558, 78, 4, 4, MINT),
        pixel_text("CAT.EXE", 708, 76, 1, MUTED),
        sprite(CAT, 606, 98, 6, {"#": "#7c708e", "w": INK, "p": PINK, "s": "#d6cedb", "a": MINT}),
        pixel_text("> HELLO WORLD_", 566, 195, 2, MINT),
        rect(638, 228, 32, 16, BORDER),
        rect(610, 244, 88, 6, LAVENDER),
        rect(502, 252, 298, 2, BORDER),
    ]
    for x in range(28, WIDTH - 28, 16):
        out.append(rect(x, 264, 8, 4, "#403653" if x % 32 else "#5c4d70"))
    return out + ["</svg>"]


def button_svg(label, width, color, icon):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="36" viewBox="0 0 {width} 36" shape-rendering="crispEdges">',
        f"<title>{escape(label)}</title>",
        pixel_box(0, 0, width, 36, BG, color),
        sprite(icon, 16, 10, 2, {"#": color}),
        pixel_text(label, 40, 11, 2, INK),
        "</svg>",
    ]


def trail_svg():
    out = svg_head(94, "Pixel trail · 贡献贪吃蛇", "GitHub 贡献记录的像素贪吃蛇。", LAVENDER)
    out += section_heading("03", "PIXEL TRAIL", "贡献足迹 / 小蛇还在继续冒险。", LAVENDER)
    out.append(pixel_text("KEEP GOING >", 678, 34, 1, LAVENDER))
    return out + ["</svg>"]
