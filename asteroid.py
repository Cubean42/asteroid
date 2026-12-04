import os
import re
import math
import random
import tkinter as tk
from tkinter import messagebox

# ---------- settings ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVEL_FILES = 7

HRANA = 0.75            # left (editor) / right (game) split
TOP = 0.2               # height of the preview band at the top of the right side
PALETTE_FRAC = 0.28     # height of the block palette, the rest of the left side is the program
COLUMNS = 5
FRAME_MS = 16           # about 60 frames per second

PX = 5                  # size of one rocket pixel, in screen pixels
FALL_SPEED = 5          # px per frame for asteroid waves
ROUND_LEAD = 120        # how far above the field a wave starts (not visible yet)
LINE_PAD = 8            # a wave counts as visible this far below the field top
FIRST_WAVE_DELAY = 60   # frames before the first wave
WAVE_GAP = 140          # frames between waves (evenly spaced)
SHOOT_COOLDOWN = 14     # frames a shot action stays "in progress"
WAIT_FRAMES = 24        # how long a wait action lasts
BULLET_SPEED = 14       # px per frame
RAIN_COUNT = 90
CELL_FRACTION = 0.6     # asteroid size relative to one column width
SAFE_DIST = 120         # arrow actions are locked when the wave is this close to the ship
PREVIEW_CELL = 10       # size of one asteroid in the preview
PREVIEW_ROW = 14        # distance between stacked waves in the preview

BLOCK_W, BLOCK_H = 160, 46
BLOCK_R = 10            # corner radius of blocks
GAP = 10                # space between blocks in the program
IND = 28                # indent of blocks inside a repeat block
ARM_H = 16              # thickness of the bottom arm of a repeat block
ARM_PAD = 2             # space between the last inner block and the arm

HAT_COLOR = "#ffd500"
MOVE_COLOR = "#4c97ff"
REPEAT_COLOR = "#ffab19"
SHOOT_COLOR = "#e0524f"
WAIT_COLOR = "#9966ff"
INSIDE_LINE = "#ff9800"     # drop line inside a repeat block
OUTSIDE_LINE = "#ffffff"    # drop line outside a repeat block
GREEN_LINE = "#33ff66"
RED_LINE = "#ff2222"

# editor look
EDITOR_BG = "#171a2e"
PANEL_FILL = "#262a45"
PANEL_BORDER = "#5a6199"
PANEL_SHADOW = "#0d0f1e"
HEADER_FILL = "#363c66"
HEADER_TEXT = "#e3e6ff"
GRID_DOT = "#343a5e"
SLOT_COLOR = "#5f679f"

# starting blocks: name in the txt file -> internal type
HAT_TYPES = {"po štarte": "start", "každé kolo": "each_round",
             "keď vidíš asteroid": "see_asteroid"}
HAT_LABELS = {v: k for k, v in HAT_TYPES.items()}

# actions: word in the txt file -> action tuple. Every action is one step of the rocket.
ACTION_WORDS = {
    "doľava": ("move", -1),
    "doprava": ("move", 1),
    "vystrel": ("shoot",),
    "čakaj": ("wait",),
    "cakaj": ("wait",),
}
ACTION_COLORS = {"move": MOVE_COLOR, "shoot": SHOOT_COLOR, "wait": WAIT_COLOR}

# 7 x 7 pixel-art asteroids. "." is empty.
SHOOT_MASK = [          # shootable rock with craters
    "..###..",
    ".#LLL#.",
    "#LL##o#",
    "#L#oo##",
    "##o###.",
    ".#####.",
    "..###..",
]
SHOOT_COLORS = {"#": "#8c7f73", "L": "#b3a496", "o": "#5e5349"}

SOLID_MASK = [          # unshootable steel crystal
    "...#...",
    "..###..",
    ".#####.",
    "##hhh##",
    ".#s#s#.",
    "..###..",
    "...#...",
]
SOLID_COLORS = {"#": "#5d6b82", "h": "#c9d6ea", "s": "#2e3648"}

# 9 x 13 pixel-art rocket. "." is empty.
SPRITE = [
    "....R....",
    "...RRR...",
    "...#W#...",
    "..#WWW#..",
    "..#WWW#..",
    "..#####..",
    ".F#####F.",
    "F.#####.F",
    "F.#D#D#.F",
    "..##D##..",
    "...#D#...",
    "...DDD...",
    "....D....",
]
COLORS = {
    "#": "#dfe3ea",
    "R": "#e53935",
    "F": "#e53935",
    "W": "#4fc3f7",
    "D": "#8a94a6",
}

HELP = {
    "blocks": ("Štart s blokmi",
               "Rakieta začína vždy v strede a vykoná blokový program zhora nadol. "
               "Na každú vlnu urobí presne jednu akciu (pohyb, výstrel alebo čakanie). "
               "Akcia sa začne, hneď ako sa vlna objaví. Čiary okolo vlny sú zelené, kým "
               "akcia nie je dokončená, potom sa zafarbia načerveno. Ak už program nemá "
               "ďalšiu akciu, rakieta počká. "
               "Ak prejde všetkými vlnami bez zásahu, level je splnený a postúpiš ďalej. "
               "Toto je jediný spôsob, ako postúpiť na ďalší level."),
    "arrows": ("Štart so šípkami",
               "Rakieta začína v strede. Šípkami doľava a doprava ju ovládaš. Na každú vlnu "
               "môžeš urobiť jednu akciu. Zelená čiara ukazuje, že akciu ešte môžeš urobiť, "
               "červená, že už je hotová (alebo je neskoro). "
               "Ak je v leveli blok vystrel, medzerníkom strieľaš, a ak je tam blok čakaj, "
               "šípkou dole čakáš. Tento režim slúži len na vyskúšanie levelu. "
               "Postup na ďalší level sa týmto nezapočíta."),
    "clear": ("Vymazať program",
              "Všetky bloky z programu v spodnej časti sa vrátia naspäť do hornej časti, "
              "odkiaľ ich môžeš znova ťahať."),
}
MSG = {
    "crash": "Narazil si do asteroidu! Uprav program a spusti ho znova.",
    "level_done": "Level splnený! Pokračuješ na ďalší level.",
    "game_done": "Gratulujeme, prešiel si všetky levely!",
    "arrows_done": "Skúšobný beh skončil. Postup na ďalší level sa týmto nezapočítava.",
}

# button placement (relative to the whole window)
BTN_X, BTN_W, BTN_H = 0.47, 0.26, 0.07
BTN_ROWS = (0.62, 0.72, 0.82)


# ---------- drawing helpers ----------
def shade(color, factor):
    """Multiplies the RGB values of a hex color. factor < 1 is darker, > 1 lighter."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    clamp = lambda v: max(0, min(255, int(v)))
    return "#%02x%02x%02x" % (clamp(r * factor), clamp(g * factor), clamp(b * factor))


def rounded_pts(x0, y0, x1, y1, r):
    """Corner points for a smooth polygon with rounded corners."""
    return [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r,
            x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
            x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]


def is_light(color):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b > 150


def draw_sprite(canvas, mask, palette, cx, cy, size, angle, tags):
    """Draws a pixel-art mask rotated by angle, centered at (cx, cy)."""
    n = len(mask)
    half = (n - 1) / 2
    pa = size / n                   # size of one sprite pixel
    h = pa * 0.55                   # half size of a drawn pixel (slight overlap)
    ca, sa = math.cos(angle), math.sin(angle)
    for i, row in enumerate(mask):
        for j, ch in enumerate(row):
            if ch in palette:
                dx = (j - half) * pa
                dy = (i - half) * pa
                x = cx + dx * ca - dy * sa
                y = cy + dx * sa + dy * ca
                canvas.create_rectangle(x - h, y - h, x + h, y + h,
                                        fill=palette[ch], outline="", tags=tags)


# ---------- level file parsing ----------
def parse_blocks(lines):
    """
    Palette templates and the starting block type.
      start: každé kolo         -> starting block (default: po štarte)
      1:opakuj 5x               -> repeat 5 times, available once
      2:doľava                  -> action: move one column left, available twice
      2:doprava                 -> action: move one column right, available twice
      1:vystrel                 -> action: shoot, available once
      2:čakaj                   -> action: wait (also written "cakaj")
    """
    templates, hat = [], "start"
    for raw in lines:
        line = raw.strip()
        if not line or line.lower() == "start":
            continue

        m = re.fullmatch(r"start\s*:\s*(.+)", line, re.IGNORECASE)
        if m:
            name = m.group(1).strip().lower()
            if name not in HAT_TYPES:
                raise ValueError(f"Neznámy štartovací blok: {m.group(1)}")
            hat = HAT_TYPES[name]
            continue

        m = re.fullmatch(r"(?:(\d+):)?opakuj\s+(\d+)x", line, re.IGNORECASE)
        if m:
            templates.append({
                "kind": "repeat", "count": int(m.group(2)),
                "label": f"opakuj {m.group(2)}x", "color": REPEAT_COLOR,
                "stock": int(m.group(1) or 1),
            })
            continue

        m = re.fullmatch(r"(?:(\d+):)?(doľava|doprava|vystrel|čakaj|cakaj)",
                         line, re.IGNORECASE)
        if m:
            word = m.group(2).lower()
            act = ACTION_WORDS[word]
            templates.append({
                "kind": "action", "act": act,
                "label": "čakaj" if word == "cakaj" else word,
                "color": ACTION_COLORS[act[0]],
                "stock": int(m.group(1) or 1),
            })
            continue

        raise ValueError(f"Neznámy blok v súbore: {line}")
    return templates, hat


def wave_geometry(GW):
    col_w = GW / COLUMNS
    return col_w * CELL_FRACTION, col_w


def make_wave(row):
    """
    One line of the level section. 'a' is a shootable asteroid,
    'A' is an unshootable one, '.' is empty.
    """
    if len(row) != COLUMNS:
        raise ValueError(f"Riadok vlny musí mať {COLUMNS} znakov: {row}")
    cells = []
    for c, ch in enumerate(row):
        if ch not in ("a", "A"):
            continue
        if ch == "a":
            kind = "shoot"
            spin = random.choice((-1, 1)) * random.uniform(0.03, 0.07)
        else:
            kind = "solid"
            spin = random.choice((-1, 1)) * random.uniform(0.01, 0.025)
        cells.append({"c": c, "kind": kind,
                      "ang": random.uniform(0, 2 * math.pi), "spin": spin})
    return {"cells": cells, "orig": [dict(cl) for cl in cells]}


def parse_waves(lines):
    """Every non-empty line after 'level' is one wave."""
    return [make_wave(line.strip()) for line in lines if line.strip()]


def parse_level(path):
    sections = {"text": [], "bloky": [], "level": []}
    current = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            key = line.strip().lower()
            if key in sections:
                current = key
                continue
            if current is not None:
                sections[current].append(line)

    text = "\n".join(line.strip() for line in sections["text"]).strip()
    templates, hat = parse_blocks(sections["bloky"])
    waves = parse_waves(sections["level"])
    return text, hat, templates, waves


# ---------- app ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Asteroid")
        self.geometry("1200x800")
        self.minsize(1200, 800)

        # Left side: block palette (top) and program (bottom)
        self.editor = tk.Canvas(self, bg=EDITOR_BG, highlightthickness=0)
        self.editor.place(relx=0, rely=0, relwidth=HRANA, relheight=1)
        self.editor.bind("<Configure>", lambda e: self.render_editor())
        self.editor.bind("<ButtonPress-1>", self.on_press)
        self.editor.bind("<B1-Motion>", self.on_drag)
        self.editor.bind("<ButtonRelease-1>", self.on_release)

        # Right side: preview band (top), rain, asteroid waves and rocket
        self.game = tk.Canvas(self, bg="#000002", highlightthickness=0)
        self.game.place(relx=HRANA, rely=0, relwidth=1 - HRANA, relheight=1)
        self.game.bind("<Configure>", lambda e: self.draw_background())

        # Buttons on the right side of the left part, next to the program
        self.make_button("Štart s blokmi", lambda: self.request_mode("blocks"), BTN_ROWS[0])
        self.make_button("Štart so šípkami", lambda: self.request_mode("arrows"), BTN_ROWS[1])
        self.make_button("Vymazať program", self.clear_program, BTN_ROWS[2])

        self.bind("<Left>", lambda e: self.key_action(("move", -1)))
        self.bind("<Right>", lambda e: self.key_action(("move", 1)))
        self.bind("<space>", lambda e: self.key_shoot())
        self.bind("<Down>", lambda e: self.key_wait())

        # Level state
        self.templates = []
        self.waves = []
        self.program = []
        self.level_idx = 1
        self.hat = "start"        # starting block type of the current level
        self.has_shoot = False    # level contains a vystrel block
        self.has_wait = False     # level contains a čakaj block

        # Run state
        self.state = "idle"       # "idle" or "running"
        self.mode = None          # "blocks" or "arrows"
        self.seen = {"blocks": False, "arrows": False, "clear": False}
        self.drag = None          # list of blocks being dragged (a repeat carries its contents)
        self.grab_dx = 0          # pointer offset from the left edge of the dragged block
        self.next_id_value = 0
        self.frame = 0
        self.queue = []           # actions still to run: ("move", dir), ("shoot",), ("wait",)
        self.body = []            # full action list of the program (for "každé kolo")
        self.active = None        # (wave index, action) currently in progress
        self.wait_left = 0        # frames left of a wait action
        self.target_col = COLUMNS // 2
        self.cooldown = 0
        self.flash = 0            # muzzle flash frames
        self.bullets = []         # [x, y]
        self.particles = []       # [x, y, vx, vy, life, max_life, color]
        self.x = None
        self.lean = 0.0
        self.flames = []
        self.view = (0, 0)
        self.rain = [[random.random(), random.uniform(0, 800),
                      random.uniform(30, 46), random.randint(10, 22)]
                     for _ in range(RAIN_COUNT)]

        self.after(FRAME_MS, self.tick)
        self.after(100, lambda: self.load_level(1))
    def make_button(self, text, cmd, rely):
        tk.Button(self, text=text, takefocus=0, font=("Helvetica", 12, "bold"),
                  command=lambda: (self.focus_set(), cmd())).place(
            relx=BTN_X, rely=rely, relwidth=BTN_W, relheight=BTN_H)

    # ----- helpers -----
    def new_id(self):
        self.next_id_value += 1
        return self.next_id_value

    def palette_h(self, EH):
        return int(EH * PALETTE_FRAC)

    def palette_pos(self, i):
        EW = self.editor.winfo_width()
        per_row = max(1, (EW - 16) // (BLOCK_W + 18))
        return 16 + (i % per_row) * (BLOCK_W + 18), 62 + (i // per_row) * (BLOCK_H + 34)

    def field_top(self, GH):
        """Top of the play field. The band above it holds the preview."""
        return GH * TOP

    def wave_top(self, w, GH):
        return self.field_top(GH) - ROUND_LEAD + (self.frame - w["spawn"]) * FALL_SPEED

    def visible(self, w, GH):
        return self.wave_top(w, GH) >= self.field_top(GH) + LINE_PAD

    def wave_cells(self, w, GW, GH):
        """Returns the wave's top and a list of (cell, rect) for its asteroids."""
        cell, col_w = wave_geometry(GW)
        top = self.wave_top(w, GH)
        out = []
        for cl in w["cells"]:
            x0 = cl["c"] * col_w + (col_w - cell) / 2
            out.append((cl, (x0, top, x0 + cell, top + cell)))
        return top, out

    def ship_bottom(self, GH):
        return GH - 30

    def ship_top(self, GH):
        return self.ship_bottom(GH) - len(SPRITE) * PX

    def layout(self):
        """
        Positions of program blocks, the C-shaped arms of repeat blocks, and the
        drop-line positions. sep_in[k] is where a block placed inside before block k goes,
        sep_out[k] is where a block placed outside before block k goes.
        """
        EH = self.editor.winfo_height()
        y = self.palette_h(EH) + 34
        n = len(self.program)
        pos, arms = [], []
        sep_in, sep_out = [None] * (n + 1), [None] * (n + 1)
        group_top = None
        for idx, b in enumerate(self.program):
            if b["kind"] == "repeat":
                group_top = y
            x = 16 + IND if b.get("inside") else 16
            pos.append((x, y))
            raw_bottom = y + BLOCK_H
            sep_in[idx + 1] = raw_bottom + GAP / 2
            bottom = raw_bottom
            nxt_inside = idx + 1 < n and self.program[idx + 1].get("inside")
            if group_top is not None and not nxt_inside:
                a0 = raw_bottom + ARM_PAD
                a1 = a0 + ARM_H
                arms.append((group_top, a0, a1))
                bottom = a1
                group_top = None
            sep_out[idx + 1] = bottom + GAP / 2
            y = bottom + GAP
        return pos, arms, sep_in, sep_out, y

    # ----- levels -----
    def load_level(self, idx):
        path = os.path.join(BASE_DIR, f"{idx}.txt")
        try:
            text, hat, templates, waves = parse_level(path)
        except (OSError, ValueError) as err:
            messagebox.showerror("Chyba", f"Nepodarilo sa načítať {path}:\n{err}")
            self.destroy()
            return
        if not waves:
            messagebox.showerror("Chyba", f"Level {idx + 1} neobsahuje žiadne vlny.")
            self.destroy()
            return

        for i, w in enumerate(waves):
            w["spawn"] = FIRST_WAVE_DELAY + i * WAVE_GAP
            w["spawned"] = False
            w["seen"] = False
            w["phase"] = "pending"

        self.level_idx = idx
        self.templates = templates
        self.waves = waves
        self.hat = hat
        self.has_shoot = any(t["kind"] == "action" and t["act"][0] == "shoot"
                             for t in templates)
        self.has_wait = any(t["kind"] == "action" and t["act"][0] == "wait"
                            for t in templates)
        self.program = [{"kind": "hat", "label": HAT_LABELS[hat], "color": HAT_COLOR,
                         "id": self.new_id(), "inside": False}]
        self.state = "idle"
        self.mode = None
        self.frame = 0
        self.queue = []
        self.body = []
        self.active = None
        self.wait_left = 0
        self.cooldown = 0
        self.flash = 0
        self.bullets = []
        self.flames = []
        self.drag = None
        self.reset_rocket()
        self.render_editor()
        messagebox.showinfo(f"Level {idx + 1}", text or f"Level {idx + 1}", parent=self)

    def reset_rocket(self):
        """The rocket always starts in the middle column."""
        self.target_col = COLUMNS // 2
        self.x = None             # step() puts it exactly on the target column
        self.lean = 0.0

    def stop_run(self):
        self.state = "idle"
        self.queue = []
        self.bullets = []
        self.active = None

    def finish_run(self):
        mode = self.mode
        self.stop_run()
        if mode == "arrows":
            messagebox.showinfo("Skúšobný beh", MSG["arrows_done"], parent=self)
            return
        next_idx = self.level_idx + 1
        if next_idx <= LEVEL_FILES and os.path.exists(
                os.path.join(BASE_DIR, f"{next_idx}.txt")):
            messagebox.showinfo("Hotovo", MSG["level_done"], parent=self)
            self.load_level(next_idx)
        else:
            messagebox.showinfo("Koniec", MSG["game_done"], parent=self)

    def crash(self):
        self.stop_run()
        messagebox.showinfo("Narazil si", MSG["crash"], parent=self)

    # ----- running a program -----
    def build_body(self):
        """Actions inside a repeat block are repeated count times."""
        actions = []
        items = self.program[1:]
        i = 0
        while i < len(items):
            b = items[i]
            if b["kind"] == "repeat":
                inner, j = [], i + 1
                while j < len(items) and items[j].get("inside"):
                    if items[j]["kind"] == "action":
                        inner.append(items[j]["act"])
                    j += 1
                actions.extend(inner * b["count"])
                i = j
            else:
                if b["kind"] == "action" and not b.get("inside"):
                    actions.append(b["act"])
                i += 1
        return actions

    def request_mode(self, mode):
        if self.state == "running":
            return
        if not self.seen[mode]:
            title, text = HELP[mode]
            messagebox.showinfo(title, text, parent=self)
            self.seen[mode] = True
        self.start_run(mode)

    def start_run(self, mode):
        self.mode = mode
        self.body = self.build_body() if mode == "blocks" else []
        self.queue = list(self.body) if (mode == "blocks" and self.hat == "start") else []
        self.active = None
        self.wait_left = 0
        for w in self.waves:
            w["cells"] = [dict(cl) for cl in w["orig"]]    # restore shot asteroids
            w["spawned"] = False
            w["seen"] = False
            w["phase"] = "pending"
        self.reset_rocket()
        self.cooldown = 0
        self.flash = 0
        self.bullets = []
        self.flames = []
        self.frame = 0
        self.state = "running"

    def clear_program(self):
        if self.state == "running":
            return
        if not self.seen["clear"]:
            title, text = HELP["clear"]
            messagebox.showinfo(title, text, parent=self)
            self.seen["clear"] = True
        for b in self.program[1:]:
            self.templates[b["tkey"]]["stock"] += 1
        self.program = self.program[:1]
        self.render_editor()

    # ----- actions: one per wave -----
    def current_wave(self):
        """Index of the first wave whose action is not done yet (None if all are done)."""
        for i, w in enumerate(self.waves):
            if w["phase"] != "done":
                return i
        return None

    def can_act(self, i, GH):
        """An action for wave i may start when it is visible and the previous wave has passed."""
        if not self.visible(self.waves[i], GH):
            return False
        if i > 0 and self.wave_top(self.waves[i - 1], GH) <= self.ship_bottom(GH):
            return False
        return True

    def locked(self, i, GW, GH):
        """Too late for wave i: it passed the rocket (or, with arrows, it is too close)."""
        cell, _ = wave_geometry(GW)
        top = self.wave_top(self.waves[i], GH)
        if top > self.ship_bottom(GH):
            return True
        return self.mode == "arrows" and top + cell >= self.ship_top(GH) - SAFE_DIST

    def begin_action(self, i, act, GH):
        kind = act[0]
        if kind == "move":
            self.target_col = max(0, min(COLUMNS - 1, self.target_col + act[1]))
        elif kind == "shoot":
            self.fire(GH)
        else:
            self.wait_left = WAIT_FRAMES
        self.waves[i]["phase"] = "active"
        self.active = (i, act)

    def action_done(self, GW):
        kind = self.active[1][0]
        if kind == "move":
            target_x = (self.target_col + 0.5) * (GW / COLUMNS)
            return abs(target_x - self.x) < 2
        if kind == "shoot":
            return self.cooldown == 0
        return self.wait_left == 0

    def update_actions(self, GW, GH):
        """
        Every wave gets exactly one action. Its lines are green until that action is finished.
        Blocks mode takes the next action from the program (or waits if there is none).
        """
        i = self.current_wave()
        if i is None:
            return
        w = self.waves[i]
        if w["phase"] == "active":
            if self.action_done(GW) or self.wave_top(w, GH) > self.ship_bottom(GH):
                w["phase"] = "done"
                self.active = None
            return
        if self.locked(i, GW, GH):
            w["phase"] = "done"                  # too late for this wave
            return
        if self.mode == "blocks" and self.can_act(i, GH):
            act = self.queue.pop(0) if self.queue else ("wait",)
            self.begin_action(i, act, GH)

    def key_action(self, act):
        """Arrows mode: the player makes the one action of the current wave."""
        if self.state != "running" or self.mode != "arrows":
            return
        GW, GH = self.view
        if GW < 50 or GH < 50 or self.x is None:
            return
        i = self.current_wave()
        if i is None or self.waves[i]["phase"] != "pending":
            return
        if not self.can_act(i, GH) or self.locked(i, GW, GH):
            return
        self.begin_action(i, act, GH)

    def key_shoot(self):
        if self.has_shoot:
            self.key_action(("shoot",))

    def key_wait(self):
        if self.has_wait:
            self.key_action(("wait",))

    def fire(self, GH):
        self.bullets.append([self.x, self.ship_top(GH)])
        self.flash = 4
        self.cooldown = SHOOT_COOLDOWN

    def trigger_hats(self, GH):
        """Adds the program body to the queue for the 'každé kolo' and 'keď vidíš asteroid' starts."""
        if self.mode != "blocks":
            return
        for w in self.waves:
            if not w["spawned"] and self.frame >= w["spawn"]:
                w["spawned"] = True
                if self.hat == "each_round":
                    self.queue.extend(self.body)
            if not w["seen"] and self.visible(w, GH):
                w["seen"] = True
                if self.hat == "see_asteroid":
                    self.queue.extend(self.body)

    def move_bullets(self, GW, GH):
        ft = self.field_top(GH)
        cell, col_w = wave_geometry(GW)
        alive = []
        for bx, by in self.bullets:
            by -= BULLET_SPEED
            if by < ft:
                continue
            hit = False
            for w in self.waves:
                if hit or not self.visible(w, GH):
                    continue
                top = self.wave_top(w, GH)
                for cl in list(w["cells"]):
                    x0 = cl["c"] * col_w + (col_w - cell) / 2
                    if x0 <= bx <= x0 + cell and top <= by <= top + cell:
                        hit = True
                        if cl["kind"] == "shoot":
                            w["cells"].remove(cl)
                            self.explode(x0 + cell / 2, top + cell / 2, SHOOT_COLORS)
                        else:
                            self.spark(bx, by)
                        break
            if not hit:
                alive.append([bx, by])
        self.bullets = alive

    def explode(self, x, y, palette):
        colors = list(palette.values()) + ["#ffe066", "#ffffff"]
        for _ in range(18):
            ang = random.uniform(0, 2 * math.pi)
            sp = random.uniform(1, 4.5)
            life = random.randint(14, 26)
            self.particles.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp,
                                   life, life, random.choice(colors)])

    def spark(self, x, y):
        for _ in range(6):
            ang = random.uniform(0, 2 * math.pi)
            sp = random.uniform(0.5, 2.5)
            life = random.randint(6, 10)
            self.particles.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp,
                                   life, life, "#fff59d"])

    def update_particles(self):
        for p in self.particles:
            p[0] += p[2]
            p[1] += p[3]
            p[4] -= 1
        self.particles = [p for p in self.particles if p[4] > 0]

    def hit_asteroid(self, GW, GH, bottom):
        rw = len(SPRITE[0]) * PX
        rh = len(SPRITE) * PX
        rx0, rx1 = self.x - rw / 2 + 4, self.x + rw / 2 - 4
        ry0, ry1 = bottom - rh + 4, bottom - 4
        for w in self.waves:
            if not self.visible(w, GH):
                continue
            _, rects = self.wave_cells(w, GW, GH)
            for _, (x0, y0, x1, y1) in rects:
                if x0 < rx1 and x1 > rx0 and y0 < ry1 and y1 > ry0:
                    return True
        return False

    def all_passed(self, GH):
        return all(self.wave_top(w, GH) >= GH for w in self.waves)

    # ----- main loop -----
    def tick(self):
        GW, GH = self.game.winfo_width(), self.game.winfo_height()
        if GW > 50 and GH > 50:
            self.view = (GW, GH)
            self.step(GW, GH)
            if self.x is None:                      # reset_rocket() ran during step()
                self.x = (self.target_col + 0.5) * (GW / COLUMNS)
            self.draw(GW, GH)            
        self.after(FRAME_MS, self.tick)

    def step(self, GW, GH):
        col_w = GW / COLUMNS
        bottom = self.ship_bottom(GH)
        target_x = (self.target_col + 0.5) * col_w
        if self.x is None:
            self.x = target_x
        dx = (target_x - self.x) * 0.12
        self.x += dx
        target_lean = max(-1, min(1, dx / 6))
        self.lean += (target_lean - self.lean) * 0.2

        for w in self.waves:
            for cl in w["cells"]:
                cl["ang"] += cl["spin"]
        self.update_particles()

        if self.state != "running":
            return
        self.frame += 1
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.wait_left > 0:
            self.wait_left -= 1
        if self.flash > 0:
            self.flash -= 1
        self.trigger_hats(GH)
        self.update_actions(GW, GH)
        self.move_bullets(GW, GH)
        if self.hit_asteroid(GW, GH, bottom):
            self.crash()
        elif self.all_passed(GH):
            self.finish_run()

    def draw_background(self):
        c = self.game
        c.delete("bg")
        GW, GH = c.winfo_width(), c.winfo_height()
        if GW < 2:
            return
        ft = self.field_top(GH)
        # dimmed preview band, with the same column lines as the play field
        c.create_rectangle(0, 0, GW, ft, fill="#06061c", outline="", tags="bg")
        col_w = GW / COLUMNS
        for i in range(COLUMNS):
            x0, x1 = i * col_w + 2, (i + 1) * col_w - 2
            c.create_rectangle(x0, 0, x1, ft, fill="#0c0c28", outline="", tags="bg")
            c.create_rectangle(x0, ft, x1, GH, fill="#0d0d1c", outline="", tags="bg")
        # borders: between the preview and the field, and against the editor
        c.create_line(0, ft, GW, ft, fill="#4a4aa0", width=3, tags="bg")
        c.create_line(0, ft + 3, GW, ft + 3, fill="#1a1a44", width=2, tags="bg")
        c.create_line(1, 0, 1, GH, fill=PANEL_BORDER, width=3, tags="bg")
        c.tag_lower("bg")

    def draw(self, GW, GH):
        c = self.game
        c.delete("dyn")
        cell, _ = wave_geometry(GW)
        bottom = self.ship_bottom(GH)

        # Fast rain: short vertical particles, parallel to the spaceship
        for s in self.rain:
            s[1] += s[2]
            if s[1] > GH:
                s[1] = -s[3]
                s[0] = random.random()
            x = s[0] * GW
            c.create_line(x, s[1], x, s[1] + s[3], fill="#8fa8ff", width=2, tags="dyn")

        # Explosion debris
        for p in self.particles:
            size = 4 if p[4] > p[5] * 0.4 else 3
            c.create_rectangle(p[0], p[1], p[0] + size, p[1] + size,
                               fill=p[6], outline="", tags="dyn")

        # Asteroid waves: lines are green until the wave's action is done, then red
        if self.state == "running":
            for w in self.waves:
                if not self.visible(w, GH):
                    continue
                top, rects = self.wave_cells(w, GW, GH)
                line = RED_LINE if w["phase"] == "done" else GREEN_LINE
                for ly in (top - 6, top + cell + 6):
                    c.create_line(0, ly, GW, ly, fill=line, width=2, tags="dyn")
                for cl, (x0, y0, x1, y1) in rects:
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    if cl["kind"] == "shoot":
                        draw_sprite(c, SHOOT_MASK, SHOOT_COLORS, cx, cy, cell,
                                    cl["ang"], "dyn")
                    else:
                        pulse = 0.5 + 0.5 * math.sin(self.frame * 0.12 + cl["ang"])
                        glow = "#%02x0808" % int(50 + 90 * pulse)
                        r = cell * 0.8
                        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=glow,
                                      outline="", tags="dyn")
                        draw_sprite(c, SOLID_MASK, SOLID_COLORS, cx, cy, cell,
                                    cl["ang"], "dyn")

        # Exhaust flames
        for _ in range(3):
            life = random.randint(10, 18)
            self.flames.append([self.x + random.uniform(-PX, PX), bottom,
                                -self.lean * 1.5 + random.uniform(-.6, .6),
                                random.uniform(3, 6), life, life])
        alive = []
        for f in self.flames:
            f[0] += f[2]
            f[1] += f[3]
            f[4] -= 1
            if f[4] > 0 and f[1] < GH:
                alive.append(f)
        self.flames = alive
        for x, y, _, _, life, max_life in self.flames:
            frac = life / max_life
            if frac > .6:
                color = "#ffe066"
            elif frac > .3:
                color = "#ffb020"
            else:
                color = "#ff6a00"
            size = PX if frac > .3 else PX - 2
            c.create_rectangle(x, y, x + size, y + size, fill=color,
                               outline="", tags="dyn")

        # Rocket, leaning according to its horizontal movement
        rw = len(SPRITE[0]) * PX
        rh = len(SPRITE) * PX
        left = self.x - rw / 2
        top = bottom - rh
        height = len(SPRITE)
        for r, row in enumerate(SPRITE):
            shift = round(self.lean * 2 * (height - 1 - r) / (height - 1))
            for col, char in enumerate(row):
                if char in COLORS:
                    x0 = left + (col + shift) * PX
                    y0 = top + r * PX
                    c.create_rectangle(x0, y0, x0 + PX, y0 + PX, fill=COLORS[char],
                                       outline="", tags="dyn")

        # Shots and muzzle flash
        for bx, by in self.bullets:
            c.create_rectangle(bx - 2, by, bx + 2, by + 12, fill="#fff59d",
                               outline="", tags="dyn")
            c.create_rectangle(bx - 1, by + 12, bx + 1, by + 22, fill="#ff9800",
                               outline="", tags="dyn")
        if self.flash > 0:
            nose = self.ship_top(GH)
            c.create_rectangle(self.x - 7, nose - 7, self.x + 7, nose + 1,
                               fill="#fff59d", outline="", tags="dyn")

        self.draw_preview(GW, GH)

    def draw_preview(self, GW, GH):
        """
        Top band, rotated 180 degrees: upcoming waves stack upward from the
        bottom edge of the band, so the next wave sits right above the play field.
        """
        c = self.game
        ft = self.field_top(GH)
        c.create_text(10, 8, anchor="nw", text="Ďalšie vlny",
                      font=("Helvetica", 10, "bold"), fill="#8f8fd0", tags="dyn")
        if self.state == "running":
            upcoming = [w for w in self.waves if not self.visible(w, GH)]
        else:
            upcoming = self.waves

        _, col_w = wave_geometry(GW)
        ps = PREVIEW_CELL
        y = ft - 6 - ps
        for w in upcoming:
            if y < 26:
                break
            for cl in w["cells"]:
                cx = cl["c"] * col_w + col_w / 2
                color = "#e53935" if cl["kind"] == "shoot" else "#7a1f1f"
                c.create_rectangle(cx - ps / 2, y, cx + ps / 2, y + ps,
                                   fill=color, outline="", tags="dyn")
            y -= PREVIEW_ROW

    # ----- block editor -----
    def draw_block(self, canvas, b, x, y, tags):
        """Scratch-like block: rounded corners, a drop shadow, a light top edge and a border."""
        color = b["color"]
        w, h, r = BLOCK_W, BLOCK_H, BLOCK_R
        canvas.create_polygon(rounded_pts(x + 2, y + 4, x + w + 2, y + h + 4, r),
                              smooth=True, fill=shade(color, 0.6), outline="",
                              tags=tags)
        canvas.create_polygon(rounded_pts(x, y, x + w, y + h, r),
                              smooth=True, fill=color, outline=shade(color, 0.7),
                              width=2, tags=tags)
        canvas.create_line(x + r, y + 4, x + w - r, y + 4,
                           fill=shade(color, 1.35), width=2, tags=tags)
        text_color = "#111111" if is_light(color) else "#ffffff"
        canvas.create_text(x + w / 2, y + h / 2, text=b["label"],
                           font=("Helvetica", 11, "bold"), fill=text_color, tags=tags)

    def draw_panel(self, x0, y0, x1, y1, title):
        """A rounded section panel with a drop shadow and a header strip."""
        e = self.editor
        e.create_polygon(rounded_pts(x0 + 3, y0 + 5, x1 + 3, y1 + 5, 16),
                         smooth=True, fill=PANEL_SHADOW, outline="", tags="ed")
        e.create_polygon(rounded_pts(x0, y0, x1, y1, 16),
                         smooth=True, fill=PANEL_FILL, outline=PANEL_BORDER,
                         width=3, tags="ed")
        e.create_polygon(rounded_pts(x0 + 6, y0 + 5, x1 - 6, y0 + 27, 10),
                         smooth=True, fill=HEADER_FILL, outline="", tags="ed")
        e.create_text(x0 + 20, y0 + 16, anchor="w", text=title,
                      font=("Helvetica", 10, "bold"), fill=HEADER_TEXT, tags="ed")

    def render_background(self, EW, EH, ph):
        e = self.editor
        e.create_rectangle(0, 0, EW, EH, fill=EDITOR_BG, outline="", tags="ed")
        e.create_rectangle(EW - 3, 0, EW, EH, fill=PANEL_BORDER, outline="", tags="ed")

        # block palette
        self.draw_panel(8, 8, EW - 10, ph - 6, "BLOKY  –  ťahaj ich dole do programu")

        # program workspace with a dotted grid
        px0, py0, px1, py1 = 8, ph + 4, EW - 10, EH - 10
        self.draw_panel(px0, py0, px1, py1, "PROGRAM")
        for gx in range(px0 + 18, px1 - 10, 24):
            for gy in range(py0 + 40, py1 - 10, 24):
                e.create_rectangle(gx, gy, gx + 2, gy + 2, fill=GRID_DOT,
                                   outline="", tags="ed")

        # control card behind the buttons
        cx0 = BTN_X / HRANA * EW - 12
        cx1 = (BTN_X + BTN_W) / HRANA * EW + 6
        cy0 = BTN_ROWS[0] * EH - 34
        cy1 = (BTN_ROWS[2] + BTN_H) * EH + 14
        e.create_polygon(rounded_pts(cx0 + 2, cy0 + 4, cx1 + 2, cy1 + 4, 14),
                         smooth=True, fill=PANEL_SHADOW, outline="", tags="ed")
        e.create_polygon(rounded_pts(cx0, cy0, cx1, cy1, 14),
                         smooth=True, fill="#2f3459", outline=PANEL_BORDER,
                         width=2, tags="ed")
        e.create_text((cx0 + cx1) / 2, cy0 + 17, text="OVLÁDANIE",
                      font=("Helvetica", 10, "bold"), fill=HEADER_TEXT, tags="ed")

    def render_editor(self):
        e = self.editor
        e.delete("ed")
        EW, EH = e.winfo_width(), e.winfo_height()
        if EW < 50:
            return
        ph = self.palette_h(EH)
        self.render_background(EW, EH, ph)

        for i, t in enumerate(self.templates):
            x, y = self.palette_pos(i)
            tag = f"pal{i}"
            self.draw_block(e, t, x, y, ("ed", tag))
            stock = t["stock"]
            bx, by = x + BLOCK_W - 6, y - 12          # badge on top of the block
            e.create_oval(bx - 13, by - 13, bx + 13, by + 13,
                          fill="#e53935" if stock == 0 else "#ffffff",
                          outline="#222222", tags=("ed", tag))
            e.create_text(bx, by, text=str(stock), font=("Helvetica", 10, "bold"),
                          fill="#ffffff" if stock == 0 else "#222222",
                          tags=("ed", tag))

        pos, arms, _, _, end_y = self.layout()

        # dashed hint slot while the program is empty
        if len(self.program) == 1:
            e.create_rectangle(16, end_y, 16 + BLOCK_W, end_y + BLOCK_H,
                               outline=SLOT_COLOR, dash=(5, 4), width=2, tags="ed")
            e.create_text(16 + BLOCK_W / 2, end_y + BLOCK_H / 2, text="pretiahni sem",
                          font=("Helvetica", 10), fill=SLOT_COLOR, tags="ed")

        # C-shaped arms of repeat blocks: left bar and bottom arm
        for top, a0, a1 in arms:
            e.create_rectangle(16, top + BLOCK_H - 4, 26, a1,
                               fill=REPEAT_COLOR, outline=shade(REPEAT_COLOR, 0.7),
                               tags="ed")
            e.create_rectangle(16, a0, 16 + BLOCK_W, a1,
                               fill=REPEAT_COLOR, outline=shade(REPEAT_COLOR, 0.7),
                               tags="ed")

        for i, b in enumerate(self.program):
            x, y = pos[i]
            self.draw_block(e, b, x, y, ("ed", f"prg{b['id']}"))

    def in_program(self, x, y):
        EH = self.editor.winfo_height()
        return y > self.palette_h(EH)

    def find_slot(self, ghost_left, y, group):
        """
        Picks where the dragged group goes. Returns (index, inside, line_y) or None.
        The dragged block is inside when its left edge is in the indented area, but only
        where a block inside is allowed (right after a repeat block or an inner block).
        """
        _, _, sep_in, sep_out, _ = self.layout()
        n = len(self.program)
        repeat_drag = group[0]["kind"] == "repeat"
        want_in = ghost_left >= 16 + IND / 2
        best = None
        for k in range(1, n + 1):
            prev = self.program[k - 1]
            nxt = self.program[k] if k < n else None
            opts = {}
            if nxt is None or not nxt.get("inside"):
                opts[False] = sep_out[k]
            if not repeat_drag and (prev["kind"] == "repeat" or prev.get("inside")):
                opts[True] = sep_in[k]
            if not opts:
                continue
            inside = want_in if want_in in opts else next(iter(opts))
            line = opts[inside]
            d = abs(y - line)
            if best is None or d < best[0]:
                best = (d, k, inside, line)
        if best is None:
            return None
        return best[1], best[2], best[3]

    def show_drag(self, x, y):
        e = self.editor
        e.delete("drag")
        e.delete("ins")
        ghost_left = x - self.grab_dx
        if self.in_program(x, y):
            slot = self.find_slot(ghost_left, y, self.drag)
            if slot:
                _, inside, line = slot
                x0 = 16 + IND if inside else 16
                color = INSIDE_LINE if inside else OUTSIDE_LINE
                e.create_line(x0, line, x0 + BLOCK_W, line, fill=color,
                              width=4, tags="ins")

        # Ghost of the dragged blocks, stacked, following the pointer
        top = y - BLOCK_H / 2
        for i, b in enumerate(self.drag):
            gx = ghost_left + (IND if i > 0 else 0)
            self.draw_block(e, b, gx, top + i * (BLOCK_H + GAP), ("drag",))

    def on_press(self, event):
        if self.state == "running" or self.drag is not None:
            return
        found = self.editor.find_withtag("current")
        if not found:
            return
        tag = next((t for t in self.editor.gettags(found[0])
                    if t.startswith(("pal", "prg"))), None)
        if tag is None:
            return

        if tag.startswith("pal"):
            i = int(tag[3:])
            t = self.templates[i]
            if t["stock"] <= 0:
                return                       # zero left: nothing to drag
            left = self.palette_pos(i)[0]
            t["stock"] -= 1
            block = dict(t)
            block["id"] = self.new_id()
            block["tkey"] = i
            block["inside"] = False
            group = [block]
        else:
            bid = int(tag[3:])
            idx = next(i for i, b in enumerate(self.program) if b["id"] == bid)
            if idx == 0:
                return                       # the starting block stays fixed
            pos, _, _, _, _ = self.layout()
            left = pos[idx][0]
            j = idx + 1
            if self.program[idx]["kind"] == "repeat":
                # picking up a repeat block takes its inner blocks along
                while j < len(self.program) and self.program[j].get("inside"):
                    j += 1
            group = self.program[idx:j]
            del self.program[idx:j]

        self.grab_dx = event.x - left
        self.drag = group
        self.render_editor()
        self.show_drag(event.x, event.y)

    def on_drag(self, event):
        if self.drag is not None:
            self.show_drag(event.x, event.y)

    def on_release(self, event):
        if self.drag is None:
            return
        group, self.drag = self.drag, None
        self.editor.delete("drag")
        self.editor.delete("ins")

        if self.in_program(event.x, event.y):
            slot = self.find_slot(event.x - self.grab_dx, event.y, group)
            if slot:
                k, inside, _ = slot
                group[0]["inside"] = False if group[0]["kind"] == "repeat" else inside
                for b in group[1:]:
                    b["inside"] = True
                self.program[k:k] = group
                self.render_editor()
                return

        # dropped outside the program: all blocks go back to the palette
        for b in group:
            self.templates[b["tkey"]]["stock"] += 1
        self.render_editor()


if __name__ == "__main__":
    app = App()
    app.mainloop()