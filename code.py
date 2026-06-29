import board
import neopixel
import digitalio
import time
import random
import struct
import wifi
import socketpool
import os

OSC_HOST = os.getenv("OSC_HOST")
OSC_PORT = int(os.getenv("OSC_PORT", 9000))

pixels = neopixel.NeoPixel(board.GP0, 16, brightness=0.3, auto_write=False)

buttons = []
for pin in [board.GP1, board.GP2, board.GP3, board.GP4, board.GP5,
            board.GP6, board.GP7, board.GP8, board.GP9, board.GP10,
            board.GP11, board.GP12, board.GP13, board.GP14, board.GP15,
            board.GP16]:
    btn = digitalio.DigitalInOut(pin)
    btn.direction = digitalio.Direction.INPUT
    btn.pull = digitalio.Pull.UP
    buttons.append(btn)

wifi.radio.connect(os.getenv("CIRCUITPY_WIFI_SSID"), os.getenv("CIRCUITPY_WIFI_PASSWORD"))
pool = socketpool.SocketPool(wifi.radio)
sock = pool.socket(pool.AF_INET, pool.SOCK_DGRAM)

def osc_message(address, *args):
    def pad4(b):
        return b + b'\x00' * ((4 - len(b) % 4) % 4)
    tag = ','
    arg_bytes = b''
    for a in args:
        if isinstance(a, int):
            tag += 'i'
            arg_bytes += struct.pack('>i', a)
        elif isinstance(a, float):
            tag += 'f'
            arg_bytes += struct.pack('>f', a)
    return pad4(address.encode() + b'\x00') + pad4(tag.encode() + b'\x00') + arg_bytes

def hsv_to_rgb(h, v):
    i = int(h * 6.0)
    f = h * 6.0 - i
    q = v * (1.0 - f)
    t = v * f
    i = i % 6
    if i == 0:
        r, g, b = v, t, 0.0
    elif i == 1:
        r, g, b = q, v, 0.0
    elif i == 2:
        r, g, b = 0.0, v, t
    elif i == 3:
        r, g, b = 0.0, q, v
    elif i == 4:
        r, g, b = t, 0.0, v
    else:
        r, g, b = v, 0.0, q
    return (int(r * 255), int(g * 255), int(b * 255))

def random_color(v_min, v_max):
    return hsv_to_rgb(random.random(), random.uniform(v_min, v_max))

RIPPLE_INTERVAL = 0.0675  # 50% slower than the original 0.045

class Effect:
    def __init__(self, origin, color, max_steps, fade_steps):
        self.origin = origin
        self.color = color
        self.step = 0
        self.max_steps = max_steps
        self.fade_steps = fade_steps
        self.last_update = time.monotonic()
        self.interval = RIPPLE_INTERVAL
        self.done = False

    def update(self):
        now = time.monotonic()
        if now - self.last_update < self.interval:
            return
        self.last_update = now
        self.step += 1
        if self.step > self.max_steps + self.fade_steps:
            self.done = True

    def add(self, canvas, i, fade):
        r, g, b = self.color
        canvas[i] = (
            canvas[i][0] + int(r * fade),
            canvas[i][1] + int(g * fade),
            canvas[i][2] + int(b * fade),
        )

class DiamondRipple(Effect):
    def __init__(self, origin, color):
        super().__init__(origin, color, max_steps=16, fade_steps=8)

    def render(self, canvas):
        ox, oy = led_position(self.origin)
        for i in range(16):
            x, y = led_position(i)
            dist = abs(x - ox) + abs(y - oy)
            if dist == self.step:
                self.add(canvas, i, 1.0)
            elif dist < self.step:
                fade = max(0.0, 1.0 - (self.step - dist) / 4.0)
                self.add(canvas, i, fade)

class CrossRipple(Effect):
    def __init__(self, origin, color):
        super().__init__(origin, color, max_steps=4, fade_steps=8)

    def render(self, canvas):
        ox, oy = led_position(self.origin)
        for i in range(16):
            x, y = led_position(i)
            if x != ox and y != oy:
                continue
            dist = abs(x - ox) + abs(y - oy)
            if dist == self.step:
                self.add(canvas, i, 1.0)
            elif dist < self.step:
                fade = max(0.0, 1.0 - (self.step - dist) / 4.0)
                self.add(canvas, i, fade)

class RandomSparkleRipple(Effect):
    def __init__(self, origin, color):
        super().__init__(origin, color, max_steps=16, fade_steps=8)
        self.active = [random.random() < 0.5 for _ in range(16)]

    def render(self, canvas):
        ox, oy = led_position(self.origin)
        for i in range(16):
            if not self.active[i]:
                continue
            x, y = led_position(i)
            dist = abs(x - ox) + abs(y - oy)
            if dist == self.step:
                self.add(canvas, i, 1.0)
            elif dist < self.step:
                fade = max(0.0, 1.0 - (self.step - dist) / 4.0)
                self.add(canvas, i, fade)

class SnakeChaseRipple(Effect):
    TRAIL = 3

    def __init__(self, origin, color):
        super().__init__(origin, color, max_steps=16, fade_steps=self.TRAIL)

    def render(self, canvas):
        for back in range(self.TRAIL + 1):
            s = self.step - back
            if s < 0 or s > 15:
                continue
            i = (self.origin + s) % 16
            fade = 1.0 if back == 0 else max(0.0, 1.0 - back / float(self.TRAIL))
            self.add(canvas, i, fade)

class SolidFlash(Effect):
    HOLD = 4

    def __init__(self, origin, color):
        super().__init__(origin, color, max_steps=self.HOLD, fade_steps=8)

    def render(self, canvas):
        if self.step <= self.max_steps:
            fade = 1.0
        else:
            fade = max(0.0, 1.0 - (self.step - self.max_steps) / float(self.fade_steps))
        self.add(canvas, self.origin, fade)

def make_effect(origin):
    roll = random.random()
    if roll < 0.5:
        return SolidFlash(origin, random_color(0.5, 0.8))
    choice = random.randint(0, 3)
    color = random_color(0.8, 1.0)
    if choice == 0:
        return DiamondRipple(origin, color)
    elif choice == 1:
        return CrossRipple(origin, color)
    elif choice == 2:
        return RandomSparkleRipple(origin, color)
    else:
        return SnakeChaseRipple(origin, color)

def led_position(i):
    row = i // 4
    col = i % 4 if row % 2 == 0 else 3 - (i % 4)
    return (col, row)

def button_to_led(b):
    # GP switch wiring runs each row in the opposite direction to the LED wiring.
    row = b // 4
    col = 3 - (b % 4)
    return row * 4 + col

ripples = []
pressed = [False] * 16

pixels.fill((0, 0, 0))
pixels.show()

while True:
    for i, btn in enumerate(buttons):
        if not btn.value and not pressed[i]:
            pressed[i] = True
            ripples.append(make_effect(button_to_led(i)))
            try:
                sock.sendto(osc_message("/picofighter/button", i, 1), (OSC_HOST, OSC_PORT))
            except Exception:
                pass
        elif btn.value and pressed[i]:
            pressed[i] = False
            try:
                sock.sendto(osc_message("/picofighter/button", i, 0), (OSC_HOST, OSC_PORT))
            except Exception:
                pass

    for r in ripples:
        r.update()
    ripples = [r for r in ripples if not r.done]

    canvas = [(0, 0, 0)] * 16
    for r in ripples:
        r.render(canvas)
    for i in range(16):
        pixels[i] = (min(255, canvas[i][0]),
                     min(255, canvas[i][1]),
                     min(255, canvas[i][2]))
    pixels.show()
