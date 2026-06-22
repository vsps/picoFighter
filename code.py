import board
import neopixel
import digitalio
import time
import random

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

def random_color():
    return (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))

class Ripple:
    def __init__(self, origin, color):
        self.origin = origin
        self.color = color
        self.step = 0
        self.max_steps = 16
        self.last_update = time.monotonic()
        self.interval = 0.03
        self.done = False

    def update(self):
        now = time.monotonic()
        if now - self.last_update < self.interval:
            return
        self.last_update = now
        self.step += 1
        if self.step > self.max_steps + 8:
            self.done = True

    def render(self, canvas):
        origin_pos = led_position(self.origin)
        for i in range(16):
            pos = led_position(i)
            dist = abs(pos[0] - origin_pos[0]) + abs(pos[1] - origin_pos[1])
            if dist == self.step:
                r, g, b = self.color
                canvas[i] = (canvas[i][0] + r, canvas[i][1] + g, canvas[i][2] + b)
            elif dist < self.step:
                fade = max(0.0, 1.0 - (self.step - dist) / 4.0)
                r, g, b = self.color
                canvas[i] = (
                    canvas[i][0] + int(r * fade),
                    canvas[i][1] + int(g * fade),
                    canvas[i][2] + int(b * fade)
                )

def led_position(i):
    row = i // 4
    col = i % 4 if row % 2 == 0 else 3 - (i % 4)
    return (col, row)

ripples = []
pressed = [False] * 16

pixels.fill((0, 0, 0))
pixels.show()

while True:
    # check buttons
    for i, btn in enumerate(buttons):
        if not btn.value and not pressed[i]:
            pressed[i] = True
            ripples.append(Ripple(i, random_color()))
        elif btn.value:
            pressed[i] = False

    # update ripples
    for r in ripples:
        r.update()
    ripples = [r for r in ripples if not r.done]

    # render all ripples onto blank canvas, clamp to 255
    canvas = [(0, 0, 0)] * 16
    for r in ripples:
        r.render(canvas)
    for i in range(16):
        pixels[i] = (min(255, canvas[i][0]),
                     min(255, canvas[i][1]),
                     min(255, canvas[i][2]))
    pixels.show()