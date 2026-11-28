#!/usr/bin/env python3
"""THE WORLD -- front page for Saturday 28 November 2026.

Draws a dense newspaper front page (masthead, lead story, 40 story
cells, footer) with the Python standard library only and writes
entry.png into $MAKEFUN_OUTPUT_DIR. No network, no Pillow, no
timestamps: two runs write identical bytes.
"""
import os
import struct
import zlib

W, H = 1024, 1024

INK = (18, 18, 18)
PAPER = (250, 247, 238)
GREY = (92, 88, 80)
RED = (178, 34, 28)
BLUE = (28, 68, 128)
LIGHT = (232, 226, 214)
RULE = (120, 114, 102)


# ---------------------------------------------------------------- PNG out
def write_png(path, img, w, h):
    raw = b"".join(b"\x00" + bytes(img[y * w * 3:(y + 1) * w * 3])
                   for y in range(h))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def rect(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def triangle(self, ax, ay, bx, by, cx, cy, c):
        # Filled triangle by scanlines; vertices in any order.
        pts = sorted(((ax, ay), (bx, by), (cx, cy)), key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        for yy in range(y0, y2 + 1):
            if yy < y1:
                xa = x0 + (x1 - x0) * (yy - y0) / max(1, y1 - y0)
                xb = x0 + (x2 - x0) * (yy - y0) / max(1, y2 - y0)
            else:
                xa = x1 + (x2 - x1) * (yy - y1) / max(1, y2 - y1)
                xb = x0 + (x2 - x0) * (yy - y0) / max(1, y2 - y0)
            lo, hi = sorted((int(round(xa)), int(round(xb))))
            self.fill(lo, yy, hi - lo + 1, 1, c)

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.fill(cx - dx, yy, 2 * dx + 1, 1, c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 bits, written as strings. Lowercase maps to
# uppercase; curly quotes and dashes are normalised before drawing.
FONT = {
"A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
"B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
"C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
"D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
"E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
"F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
"G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
"H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
"I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
"J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
"K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
"L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
"M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
"N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
"O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
"P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
"Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
"R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
"S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
"T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
"U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
"V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
"W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
"X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
"Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
"Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
}

FONT.update({
"0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
"1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
"2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
"3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
"4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
"5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
"6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
"7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
"8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
"9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
" ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
"'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
"-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
"(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
"/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
"%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
"$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
"&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
"!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
"?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
'"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
"+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
"=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
"*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
"#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
"@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
"_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
})


def norm(text):
    return (text.upper().replace("\u2019", "'").replace("\u2018", "'")
            .replace("\u201c", '"').replace("\u201d", '"')
            .replace("\u2013", "-").replace("\u2014", "-")
            .replace("\u00e9", "E").replace("\u00e8", "E"))


def text_w(text, scale):
    return len(norm(text)) * 6 * scale - scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    text = norm(text)
    cx = x
    for ch in text:
        g = FONT.get(ch, FONT[" "])
        for r in range(7):
            row = g[r]
            for cc in range(5):
                if row[cc] == "1":
                    cv.fill(cx + cc * scale, y + r * scale, scale, scale,
                            color)
                    if bold:
                        cv.fill(cx + cc * scale + 1, y + r * scale,
                                scale, scale, color)
        cx += 6 * scale
    return cx


def wrap(text, max_w, scale):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    words = norm(text).split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def wrap_balanced(text, max_w, scale):
    """Split into two lines of near-equal width (no orphan word)."""
    words = norm(text).split(" ")
    full = " ".join(words)
    if text_w(full, scale) <= max_w:
        return [full]
    best = None
    for k in range(1, len(words)):
        l1 = " ".join(words[:k])
        l2 = " ".join(words[k:])
        if text_w(l1, scale) <= max_w and text_w(l2, scale) <= max_w:
            score = abs(text_w(l1, scale) - text_w(l2, scale))
            if best is None or score < best[0]:
                best = (score, [l1, l2])
    if best:
        return best[1]
    return wrap(text, max_w, scale)


def draw_para(cv, x, y, text, max_w, scale, color, leading, bold=False,
              max_lines=None, balance=False):
    lines = wrap_balanced(text, max_w, scale) if balance else wrap(
        text, max_w, scale)
    if max_lines:
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * (7 * scale + leading), ln, scale, color,
                  bold=bold)
    return len(lines)

# ---------------------------------------------------------------- stories
# Every story below is a real event of Saturday 28 November 2026,
# checked against same-day reporting (BBC, Reuters, AP, Guardian,
# France 24, Al Jazeera, SCMP and the day's wire summaries).
LEAD = ("DISASTER - KUNAR, AFGHANISTAN",
        "BLAST BESIDE AFGHAN SCHOOL KILLS 10",
        "A depot holding mining explosives blew up beside a school in "
        "Asadabad, Kunar. Most of the dead and about 110 hurt were "
        "children.")

SIDE = [
    ("POLITICS - TAIWAN",
     "KMT HOLDS TAIPEI AS DPP GAINS GROUND",
     "Chiang Wan-an kept Taipei; DPP nearly doubled seats."),
    ("POLITICS - AUSTRALIA",
     "LABOR LOSES VICTORIA AFTER 12 YEARS",
     "Carroll conceded and lost his seat. Wilson makes history."),
    ("CONFLICT - UKRAINE",
     "RUSSIA SAYS IT DOWNED 1,246 DRONES",
     "Nine civilians killed; Kyiv struck three refineries."),
]

GRID = [
    ("POLITICS - SPAIN", "SPAIN VOTES IN SNAP ELECTION AS RIGHT LEADS POLLS",
     "Polls say the People's Party and Vox could win a majority."),
    ("CONFLICT - GULF OF OMAN", "US DISABLES SHIP IT SAYS BREACHED IRAN BLOCKADE",
     "US aircraft hit the Pacific Archer after warnings."),
    ("CONFLICT - MYANMAR", "AIRSTRIKE ON WEDDING VENUE KILLS ABOUT 20",
     "Witnesses say children were among the dead in Myanmar."),
    ("JUSTICE - FALKLANDS", "TRIBUNAL REJECTS ARGENTINA BID TO HALT OIL DRILLING",
     "The sea tribunal voted 18-3 that it lacked jurisdiction."),
    ("POLITICS - ISRAEL", "NETANYAHU OFFERS EISENKOT ROTATING PREMIERSHIP",
     "The caretaker PM would let his rival serve first, two years each."),
    ("CONFLICT - GAZA", "ISRAELI STRIKE KILLS TWO MSF GUARDS IN GAZA CITY",
     "The army confirmed the strike; the WHO condemned the attack."),
    ("CONFLICT - YEMEN", "HOUTHIS AND SAUDI ARABIA TRADE ATTACKS",
     "Riyadh stopped two missiles; strikes on Sanaa hurt at least 15."),
    ("CONFLICT - KUWAIT", "IRANIAN-MADE DRONE KILLED TWO ITALIANS IN KUWAIT",
     "Italy and Kuwait blame an Iranian drone; the UN chief condemned it."),
    ("POLITICS - UKRAINE", "ZELENSKY CALLS TRUMP-PUTIN FRIENDSHIP 'STRANGE'",
     "He told the BBC Putin is an aggressor and urged the US to press on."),
    ("POLITICS - EUROPE", "EU LEADERS FAIL TO AGREE 2028-2034 BUDGET",
     "Talks on the bloc's long-term budget collapsed in Brussels."),
    ("POLITICS - GERMANY", "GERMANY PASSES RECORD 556BN EURO BUDGET FOR 2027",
     "The Bundestag voted 317-260; borrowing is the highest since WWII bar one."),
    ("JUSTICE - KENYA", "CULT LEADER GUILTY OVER 123 MORE DEATHS",
     "A Mombasa court convicted Paul Mackenzie over the Shakahola fasts."),
    ("DISASTER - PERU", "HELICOPTER CRASH KILLS EIGHT IN PERU VALLEY",
     "An Air Force helicopter crashed on a rescue mission; the pilot lived."),
    ("WEATHER - PERU", "EL NINO FLOODS HIT PERU AND ECUADOR",
     "Rains linked to El Nino flooded several cities in both countries."),
    ("HEALTH - UGANDA", "AFRICA'S FIRST MRNA EBOLA VACCINE TRIAL BEGINS",
     "Uganda began a trial against the Bundibugyo strain of Ebola."),
    ("CONFLICT - LEBANON", "UN PEACEKEEPERS PREPARE TO LEAVE SOUTH LEBANON",
     "UNIFIL's exit nears as post-conflict security stays unclear."),
    ("AID - MIDDLE EAST", "UN WARNS HUNGER WILL DEEPEN ACROSS REGION",
     "War, fuel costs and aid cuts collide, the food agencies say."),
    ("ECONOMY - ARGENTINA", "ARGENTINA BANS CENTRAL BANK FROM PRINTING MONEY",
     "Congress barred the bank from funding the government."),
    ("POLITICS - INDIA", "INDIA PROPOSES FREEZING SEAT SHARE UNTIL 2051",
     "Delhi put forward a 25-year freeze on Lok Sabha seat shares."),
    ("LAW - CANADA", "TOP COURT UPHOLDS QUEBEC RELIGIOUS SYMBOLS BAN",
     "Canada's highest court largely upheld the ban for public servants."),
    ("CYBER - USA", "US CRAFTS PLAN FOR 'BLACK-LEVEL' CYBER ATTACK",
     "Washington is drawing up a plan for a catastrophic cyber attack."),
    ("CYBER - USA", "HACKERS 'BREACHED US AIR FORCE CLOUD SYSTEMS'",
     "A report says hackers got in during upgrade work. The Pentagon denies it."),
    ("CYBER - UK", "DWP CONFIRMS CYBER-ATTACK ON ITS SYSTEMS",
     "The work and pensions department said its systems were hit."),
    ("SCIENCE - SPACE", "BEPICOLOMBO REACHES MERCURY AFTER GLITCH",
     "The European-Japanese probe arrived despite a glitch en route."),
    ("CRIME - PIRACY", "SOMALI PIRATES HIJACK UAE SHIP FROM YEMEN",
     "Security officials say pirates seized a UAE vessel off Yemen."),
    ("TECH - EUROPE", "GOOGLE TOLD TO STOP BUILDING BELGIAN DATACENTRE",
     "A court ordered Google to cease work over a missing permit."),
    ("FINANCE - JAPAN", "BANK OF JAPAN EXPLORES STABLECOINS IN BANKING",
     "The central bank is studying tokenised finance in banking."),
    ("TECH - USA", "NVIDIA HALTS SOME AI-SERVER SHIPMENTS",
     "Nvidia stopped some shipments to Southeast Asia under US export rules."),
    ("MARKETS - USA", "WALL STREET CLOSES STRONGEST WEEK IN A YEAR",
     "Stocks ended their best week in over a year as tech rallied."),
    ("MARKETS - KOREA", "SOUTH KOREAN SHARES SURGE ON STABILITY TALKS",
     "Seoul's market jumped as authorities readied emergency talks."),
    ("ENERGY - OPEC", "OPEC+ EXPECTED TO HOLD OUTPUT TARGETS",
     "The group is tipped to keep first-quarter 2027 targets unchanged."),
    ("ECONOMY - RUSSIA", "RUSSIA BANS BUCKWHEAT EXPORTS FOR SIX MONTHS",
     "Moscow halted exports to steady the domestic market."),
    ("SPORT - FOOTBALL", "BRENTFORD THRASH MAN UTD 4-0 AT OLD TRAFFORD",
     "Pochettino's home debut ended in a 4-0 thrashing."),
    ("SPORT - FOOTBALL", "KIMMICH SENT OFF AS BAYERN DRAW 0-0 AT HAMBURG",
     "The Germany midfielder was dismissed for pulling hair."),
    ("SPORT - TENNIS", "SPAIN BEAT BRITAIN 2-0 TO REACH DAVIS CUP FINAL",
     "Spain will face Italy in the final after the 2-0 win."),
    ("SPORT - RUGBY", "WALES BEAT JAPAN 40-10 TO CLOSE CAMPAIGN",
     "Wales finished their first Nations Championship with a win."),
    ("SPORT - RUGBY", "IRELAND BEAT AUSTRALIA AT TWICKENHAM",
     "Ireland beat Australia in front of 32,000 at Twickenham."),
    ("EARTHQUAKE - USA", "LA EARTHQUAKE REVISED TO MAGNITUDE 4.7",
     "The USGS revised the Los Angeles-area quake down from 5.0."),
    ("CULTURE - USA", "MACY'S PARADE POSTPONED FOR FIRST TIME IN 100 YEARS",
     "The Thanksgiving Day Parade was postponed for the first time."),
    ("FILM - USA", "CLIFF BOOTH RETURNS IN FINCHER SEQUEL",
     "Brad Pitt's Cliff Booth is back in theatres in the new sequel."),
]


def kicker_color(tag):
    head = tag.split(" - ")[0]
    if head in ("CONFLICT", "DISASTER"):
        return RED
    if head in ("POLITICS", "JUSTICE", "LAW"):
        return BLUE
    return GREY


# ---------------------------------------------------------------- layout
def draw_masthead(cv):
    title = "THE WORLD"
    tw = text_w(title, 8)
    draw_text(cv, (W - tw) // 2, 16, title, 8, INK, bold=True)
    cv.hline(16, 88, W - 32, INK, 3)
    date = "SATURDAY, 28 NOVEMBER 2026"
    dw = text_w(date, 2)
    draw_text(cv, (W - dw) // 2, 96, date, 2, INK, bold=True)
    draw_text(cv, 16, 99, "ONE DAY.", 1, GREY)
    right = "THE WHOLE WORLD."
    draw_text(cv, W - 16 - text_w(right, 1), 99, right, 1, GREY)
    cv.hline(16, 116, W - 32, INK, 2)


def draw_lead(cv):
    y0, y1 = 126, 300
    x0, x1 = 16, 636
    tag, head, body = LEAD
    draw_text(cv, x0, y0, tag, 1, RED, bold=True)
    cv.hline(x0, y0 + 12, 120, RED, 2)
    n = draw_para(cv, x0, y0 + 20, head, x1 - x0, 3, INK, 4, bold=True,
                  max_lines=2, balance=True)
    by = y0 + 20 + n * (21 + 4)
    draw_para(cv, x0, by, body, x1 - x0, 1, INK, 3, max_lines=3)
    # Pictogram: Kunar mountains under a red sun, with the toll beside it.
    bx, byy, bw, bh = x0, 228, 300, 64
    cv.fill(bx, byy, bw, bh, LIGHT)
    cv.rect(bx, byy, bw, bh, INK, 1)
    cv.circle(bx + 252, byy + 22, 10, RED)
    cv.triangle(bx + 8, byy + bh - 4, bx + 54, byy + 16,
                bx + 100, byy + bh - 4, (70, 66, 58))
    cv.triangle(bx + 74, byy + bh - 4, bx + 124, byy + 24,
                bx + 174, byy + bh - 4, INK)
    draw_text(cv, bx + 8, byy + 4, "ASADABAD, KUNAR", 1, GREY, bold=True)
    draw_text(cv, x0 + 316, 246, "10 KILLED - 110 HURT", 2, RED, bold=True)
    draw_text(cv, x0 + 316, 272, "MOSTLY CHILDREN", 1, RED, bold=True)
    cv.vline(648, y0, y1 - y0, RULE, 1)
    # Right column: three stacked stories.
    sx0, sx1 = 660, 1008
    sh = (y1 - y0 - 12) // 3
    for i, (tag, head, body) in enumerate(SIDE):
        sy = y0 + i * (sh + 6)
        draw_text(cv, sx0, sy, tag, 1, kicker_color(tag), bold=True)
        draw_para(cv, sx0, sy + 11, head, sx1 - sx0, 2, INK, 2, bold=True,
                  max_lines=2, balance=True)
        draw_para(cv, sx0, sy + 11 + 2 * 16, body, sx1 - sx0, 1, GREY, 2,
                  max_lines=1)
        if i < 2:
            cv.hline(sx0, sy + sh, sx1 - sx0, LIGHT, 1)
    cv.hline(16, 308, W - 32, INK, 2)


def draw_grid(cv):
    gx0, gy0, gx1, gy1 = 16, 318, 1008, 978
    cols, rows, gap = 4, 10, 8
    cw = (gx1 - gx0 - (cols - 1) * gap) // cols
    rh = (gy1 - gy0 - (rows - 1) * 6) // rows
    for i, (tag, head, body) in enumerate(GRID):
        r, c = divmod(i, cols)
        x = gx0 + c * (cw + gap)
        y = gy0 + r * (rh + 6)
        draw_text(cv, x, y, tag, 1, kicker_color(tag), bold=True)
        draw_para(cv, x, y + 11, head, cw, 1, INK, 2, bold=True,
                  max_lines=2, balance=True)
        draw_para(cv, x, y + 11 + 2 * 9, body, cw, 1, GREY, 2, max_lines=2)
        if c < cols - 1:
            cv.vline(x + cw + 4, y + 2, rh - 4, LIGHT, 1)
        if r < rows - 1:
            cv.hline(x, y + rh + 2, cw, LIGHT, 1)
    cv.hline(16, 984, W - 32, INK, 2)


def draw_footer(cv):
    left = "THE WORLD - SATURDAY 28 NOVEMBER 2026"
    draw_text(cv, 16, 994, left, 1, INK, bold=True)
    right = "44 STORIES - ONE DAY, THE WHOLE WORLD"
    draw_text(cv, W - 16 - text_w(right, 1), 994, right, 1, GREY)


def main():
    cv = Canvas(W, H, PAPER)
    cv.rect(4, 4, W - 8, H - 8, INK, 2)
    cv.rect(10, 10, W - 20, H - 20, RULE, 1)
    draw_masthead(cv)
    draw_lead(cv)
    draw_grid(cv)
    draw_footer(cv)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    write_png(path, cv.px, W, H)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
