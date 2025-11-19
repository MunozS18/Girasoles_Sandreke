"""
sandreke_girasoles.py

Versión embellecida de la animación de girasoles.
Lee `sunflowers.json` y ejecuta una animación visualmente enriquecida:
- fondo degradado animado
- pétalos que florecen en orden (soporta usar la lista del JSON o generar por ángulo dorado)
- capas internas para efecto de volumen
- semillas del centro con patrón de phyllotaxis
- destellos flotantes y texto animado

No requiere librerías externas (usa `tkinter`).
"""

import json
import math
import os
import sys
import random
import time
import tkinter as tk


def clamp(v, a=0, b=255):
    return max(a, min(b, int(v)))


def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(r, g, b):
    return '#{:02X}{:02X}{:02X}'.format(clamp(r), clamp(g), clamp(b))


def mix_colors(c1, c2, t):
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def hex_shade(hex_color: str, factor: float) -> str:
    # factor in [-1,1]
    r, g, b = hex_to_rgb(hex_color)
    if factor < 0:
        r = r * (1 + factor)
        g = g * (1 + factor)
        b = b * (1 + factor)
    else:
        r = r + (255 - r) * factor
        g = g + (255 - g) * factor
        b = b + (255 - b) * factor
    return rgb_to_hex(r, g, b)


def rotate_point(x, y, angle_rad):
    ca = math.cos(angle_rad)
    sa = math.sin(angle_rad)
    return x * ca - y * sa, x * sa + y * ca


def petal_points(length, width, granularity=16):
    points = []
    for i in range(granularity + 1):
        t = i / granularity
        y = -t * length
        x = -math.sin(t * math.pi) * (width / 2) * (1 - 0.25 * t)
        points.append((x, y))
    for i in range(granularity, -1, -1):
        t = i / granularity
        y = -t * length
        x = math.sin(t * math.pi) * (width / 2) * (1 - 0.25 * t)
        points.append((x, y))
    return points


class Petal:
    def __init__(self, canvas, cx, cy, angle_deg, length, width, base_color, shade, delay, grow_steps):
        self.canvas = canvas
        self.cx = cx
        self.cy = cy
        self.angle = math.radians(angle_deg)
        self.length = length
        self.width = width
        self.base_color = base_color
        self.shade = shade
        self.delay = int(delay * 1000)
        self.grow_steps = max(2, int(grow_steps))
        self.items = []

    def draw_layer(self, scale, color, outline=None, width=1):
        pts = petal_points(self.length * scale, self.width * scale, granularity=24)
        rotated = []
        for x, y in pts:
            rx, ry = rotate_point(x, y, self.angle)
            rotated.append((self.cx + rx, self.cy + ry))
        flat = [coord for p in rotated for coord in p]
        return self.canvas.create_polygon(flat, fill=color, outline=outline or hex_shade(color, -0.6), width=width)

    def draw_scaled(self, t):
        # t in [0,1] easing
        base = self.base_color
        # main layer
        main_color = hex_shade(base, -0.12 + self.shade * 0.25)
        inner_color = hex_shade(base, 0.15 + self.shade * 0.12)
        outline = hex_shade(base, -0.6)

        # create or update 3 layered polygons for depth
        scales = [t, max(0, t - 0.08), max(0, t - 0.18)]
        colors = [main_color, inner_color, mix_colors(main_color, '#FFFFFF', 0.25)]

        if not self.items:
            for s, c in zip(scales, colors):
                item = self.draw_layer(s, c, outline=outline, width=1)
                self.items.append(item)
        else:
            # update coords and colors
            for idx, (s, c) in enumerate(zip(scales, colors)):
                pts = petal_points(self.length * s, self.width * s, granularity=24)
                rotated = []
                for x, y in pts:
                    rx, ry = rotate_point(x, y, self.angle)
                    rotated.append((self.cx + rx, self.cy + ry))
                flat = [coord for p in rotated for coord in p]
                self.canvas.coords(self.items[idx], *flat)
                self.canvas.itemconfig(self.items[idx], fill=c)

    def animate(self, duration_ms, on_complete=None):
        steps = self.grow_steps
        step_time = max(1, int(duration_ms / steps))
        current = 0

        def step():
            nonlocal current
            current += 1
            tt = current / steps
            ease = (1 - math.cos(tt * math.pi)) / 2
            self.draw_scaled(ease)
            if current < steps:
                self.canvas.after(step_time, step)
            else:
                if on_complete:
                    on_complete()

        self.canvas.after(self.delay, step)


class Rose:
    """Stylized rose: layered spiral petals."""
    def __init__(self, canvas, x, y, scale=1.0, base_color='#D32F2F'):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.scale = scale
        self.base = base_color
        self.items = []

    def draw(self):
        # create layered spiral petals
        layers = 12
        for i in range(layers):
            t = i / layers
            radius = (layers - i) * 3 * self.scale
            theta = i * 25 * math.pi / 180
            cx = self.x + radius * math.cos(theta) * 0.12
            cy = self.y + radius * math.sin(theta) * 0.12
            r = max(4, int(6 * self.scale * (1 - t)))
            color = mix_colors(self.base, '#2E0E2A', t * 0.6)
            item = self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline='')
            self.items.append(item)

    def animate(self, delay_ms=0):
        # fade in by revealing items one by one
        def reveal(i=0):
            if i < len(self.items):
                self.canvas.itemconfig(self.items[i], state='normal')
                self.canvas.after(40, lambda: reveal(i + 1))

        for it in self.items:
            self.canvas.itemconfig(it, state='hidden')
        self.canvas.after(delay_ms, reveal)


class SunflowerApp:
    def __init__(self, master, data):
        self.master = master
        self.data = data
        self.cw = data.get('canvas', {}).get('width', 900)
        self.ch = data.get('canvas', {}).get('height', 700)
        self.bg_from = data.get('canvas', {}).get('bg_from', '#FFF3E0')
        self.bg_to = data.get('canvas', {}).get('bg_to', '#FFE082')
        self.canvas = tk.Canvas(master, width=self.cw, height=self.ch)
        self.canvas.pack()

        self.cx = self.cw / 2 + data.get('center', {}).get('x', 0)
        self.cy = self.ch / 2 + data.get('center', {}).get('y', -20)

        # read animation params
        anim = data.get('animation', {})
        self.frame_rate = anim.get('frame_rate', 30)
        self.grow_duration = anim.get('grow_duration', 0.6)

        # draw animated gradient background
        self.bg_layers = []
        # if both bg_from/bg_to are black, set plain black background
        if self.bg_from.lower() == '#000000' and self.bg_to.lower() == '#000000':
            self.canvas.configure(bg='#000000')
        else:
            self._draw_gradient()

        # prepare petals
        petals_json = data.get('petals', [])
        self.petals = []

        # support override to generate using golden angle for more natural density
        if anim.get('use_golden', False):
            petals_json = []

        if petals_json:
            # use list from JSON but enhance visually: increase grow steps and slightly tweak colors
            for p in petals_json:
                angle = p.get('angle', 0)
                length = p.get('length', 110)
                width = p.get('width', 28)
                color = p.get('color', '#FFC107')
                shade = p.get('shade', 0)
                delay = p.get('delay', 0)
                grow_steps = max(12, p.get('grow_steps', 12))
                # slightly deepen color for contrast on black
                color = mix_colors(color, '#FF8A65', 0.12)
                pet = Petal(self.canvas, self.cx, self.cy, angle, length, width, color, shade, delay, grow_steps)
                self.petals.append(pet)
        else:
            # auto-generate using golden angle
            n = anim.get('n_petals', 48)
            golden = 137.50776405
            # more realistic sunflower yellow palette (deep gold -> pale yellow)
            p1 = '#FFB300'  # deep gold
            p2 = '#FFC107'  # gold
            p3 = '#FFF176'  # pale
            for i in range(n):
                angle = (i * golden) % 360
                # increase petal length & width for realistic sunflower look
                length = 110 + (i % 4) * 6
                width = 22 + (i % 4) * 2
                # color gradient across the petal set for natural variation
                t = (i / max(1, n - 1))
                if t < 0.5:
                    color = mix_colors(p1, p2, t * 2)
                else:
                    color = mix_colors(p2, p3, (t - 0.5) * 2)
                shade = 0.12 + (i % 8) / 40
                delay = (i * anim.get('petal_interval', 0.04))
                grow_steps = 18  # smoother growth
                pet = Petal(self.canvas, self.cx, self.cy, angle, length, width, color, shade, delay, grow_steps)
                self.petals.append(pet)

        # add a few decorative roses on the periphery, tasteful and non-childish
        self.roses = []
        rose_positions = [(-300, -220), (320, -240), (-320, 240)]
        for idx, (ox, oy) in enumerate(rose_positions):
            rx = self.cx + ox
            ry = self.cy + oy
            scale = 1.0 + (idx * 0.2)
            rose = Rose(self.canvas, rx, ry, scale=scale, base_color=('#C2185B' if idx % 2 == 0 else '#E91E63'))
            rose.draw()
            rose.animate(delay_ms=800 + idx * 300)

        # draw center placeholder (will animate seeds later)
        r = data.get('center', {}).get('radius', 40)
        ccolor = data.get('center', {}).get('color', '#8B5A2B')
        # darker center to contrast on black
        self.center_circle = self.canvas.create_oval(self.cx - r, self.cy - r, self.cx + r, self.cy + r,
                                 fill=hex_shade(ccolor, -0.25), outline=hex_shade(ccolor, -0.6), width=2)

        # sparkle storage (subtle on romantic/black background)
        self.sparkles = []

        # message text
        self.message_id = None

        # start
        self.start_animation()

    def _draw_gradient(self):
        steps = 120
        for i in range(steps):
            t = i / (steps - 1)
            color = mix_colors(self.bg_from, self.bg_to, t)
            x0 = 0
            x1 = self.cw
            y0 = int(t * self.ch)
            y1 = int((i + 1) / steps * self.ch)
            rect = self.canvas.create_rectangle(x0, y0, x1, y1, outline='', fill=color)
            self.bg_layers.append(rect)

    def _animate_background(self):
        # subtle shift of gradient by changing colors
        shift = (math.sin(self._time / 3.0) + 1) / 2
        steps = len(self.bg_layers)
        for i, rect in enumerate(self.bg_layers):
            t = i / (steps - 1)
            c = mix_colors(self.bg_from, self.bg_to, (t + 0.1 * shift) % 1.0)
            self.canvas.itemconfig(rect, fill=c)

    def _spawn_sparkle(self):
        # small particles that float up and fade
        x = self.cx + random.uniform(-200, 200)
        y = self.cy + random.uniform(-150, 50)
        r = random.uniform(2, 6)
        c = random.choice(['#FFF59D', '#FFE082', '#FFECB3'])
        item = self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=c, outline='')
        life = 1400 + random.randint(-400, 400)
        start = self._time_ms()

        self.sparkles.append((item, start, life, x, y, r))

    def _update_sparkles(self):
        now = self._time_ms()
        alive = []
        for item, start, life, x0, y0, r in self.sparkles:
            t = (now - start) / life
            if t >= 1:
                try:
                    self.canvas.delete(item)
                except Exception:
                    pass
            else:
                # move upward and fade
                y = y0 - 80 * t
                alpha = int(255 * (1 - t))
                # approximate fade by changing color brightness
                c = rgb_to_hex(255, 235, 156 + int(80 * t))
                self.canvas.coords(item, x0 - r, y - r, x0 + r, y + r)
                self.canvas.itemconfig(item, fill=c)
                alive.append((item, start, life, x0, y0, r))
        self.sparkles = alive

    def _time_ms(self):
        # Use a real monotonic time in milliseconds. Avoid calling Tcl 'after info'
        return int(time.time() * 1000)

    def _animate_center_seeds(self):
        # after petals finish, draw seeds in phyllotaxis
        seeds = []
        count = 260
        ccolor = '#5D4037'
        for i in range(count):
            theta = i * 137.50776405 * math.pi / 180.0
            r = 0.8 * math.sqrt(i) * 3
            x = self.cx + r * math.cos(theta)
            y = self.cy + r * math.sin(theta)
            item = self.canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill=ccolor, outline='')
            self.canvas.itemconfig(item, state='hidden')
            seeds.append(item)

        def reveal(i=0):
            if i < len(seeds):
                self.canvas.itemconfig(seeds[i], state='normal')
                self.master.after(6, lambda: reveal(i + 1))

        reveal()

    def _reveal_message(self, text):
        # animate text reveal, letter by letter
        if self.message_id:
            self.canvas.delete(self.message_id)
        x = self.cx
        y = self.cy + 240
        # white text with subtle shadow for contrast on black
        shadow = self.canvas.create_text(x + 2, y + 2, text='', fill='#000000', font=('Segoe UI', 28, 'bold'))
        self.message_id = self.canvas.create_text(x, y, text='', fill='#FFFFFF', font=('Segoe UI', 28, 'bold'))

        def step(i=0, s=''):
            if i <= len(text):
                s = text[:i]
                self.canvas.itemconfig(self.message_id, text=s)
                self.master.after(80, lambda: step(i + 1, s))

        step()

    def start_animation(self):
        self._time = 0.0
        total_duration_ms = int(self.grow_duration * 1000)

        # animate petals
        for pet in self.petals:
            pet.animate(total_duration_ms)

        # schedule background and sparkles
        self._loop()

        # after most petals: reveal seeds and message
        self.master.after(int(total_duration_ms + 1800), self._animate_center_seeds)
        self.master.after(int(total_duration_ms + 2400), lambda: self._reveal_message('Para Alguien, Sin Saberlo, Suma Bonito A Mi Vida 🌻'))

    def _loop(self):
        # per-frame updates for background, sparkles, occasional spawn
        self._time += 1 / self.frame_rate
        self._animate_background()
        # spawn fewer sparkles for an elegant look
        if random.random() < 0.03:
            self._spawn_sparkle()
        self._update_sparkles()
        self.master.after(int(1000 / self.frame_rate), self._loop)


def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(here, 'sunflowers.json')
    try:
        data = load_json(json_path)
    except Exception as e:
        print('Error cargando', json_path, e)
        sys.exit(1)

    root = tk.Tk()
    root.title('Girasoles — Para ti 🌻')
    app = SunflowerApp(root, data)

    # center window on screen
    root.update_idletasks()
    w = app.cw
    h = app.ch
    x = (root.winfo_screenwidth() // 2) - (w // 2)
    y = (root.winfo_screenheight() // 2) - (h // 2)
    root.geometry(f'{w}x{h}+{x}+{y}')
    root.resizable(True, True)

    root.mainloop()


if __name__ == '__main__':
    main()

import turtle
import json

def draw_form_json(json_file):
    # Configurar turtle
    screen = turtle.Screen()
    screen.bgcolor("black")
    screen.setup(800, 800)
    t = turtle.Turtle()
    t.hideturtle()
    t.speed(0)
    screen.tracer(0)

    # Cargar regiones
    with open(json_file) as f:
        regions = json.load(f)

    # Calcular limites para centrar el dibujo
    all_points = [(p[0], p[1]) for r in regions 
                      for p in r['contour']]
    min_x = min(p[0] for p in all_points)
    max_x = max(p[0] for p in all_points)
    min_y = min(p[1] for p in all_points)
    max_y = max(p[1] for p in all_points)

    # Calcular escala y centro
    width = max_x - min_x
    height = max_y - min_y
    scale = min(600 / width, 600 / height)
    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2

    # Dibujar cada región
    for region in regions: 
        # Configurar color
        color = '#{:02x}{:02x}{:02x}'.format(
            int(region['color'][0]), 
            int(region['color'][1]), 
            int(region['color'][2])
        )
        t.color(color, color)

        # Dibujar contorno
        points = region['contour']
        t.begin_fill()
        t.penup()

        # Primer punto
        x = (points[0][0] - center_x) * scale
        y = (center_y - points[0][1]) * scale
        t.goto(x, y)
        t.pendown()

        # Resto de puntos
        for point in points[1:]:
            x = (point[0] - center_x) * scale
            y = (center_y - point[1]) * scale
            t.goto(x, y)

        # Cerrar forma 
        t.goto((points[0][0] - center_x) * scale,
               (center_y - points[0][1]) * scale)
        t.end_fill()
        screen.update()

    screen.mainloop()

if __name__ == '__main__':
    draw_form_json('sunflowers.json')