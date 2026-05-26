import asyncio
import math
import os
import random
from pathlib import Path

import pygame


DEFAULT_WIDTH = 800
DEFAULT_HEIGHT = 600
MIN_WIDTH = 400
MIN_HEIGHT = 300
BASE_W = 200
BASE_H = 150
SCALE = 4
FPS = 60
VOLUME_STEP = 0.05
ASSET_DIR = Path(__file__).resolve().parent / "assets"
MUSIC_PATH = ASSET_DIR / "dot_music_theme.wav"

# Keep SDL from minimizing or interrupting the app when focus changes.
os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")
os.environ.setdefault("SDL_HINT_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")


def clamp(value, low, high):
    return max(low, min(high, value))


def make_music(path):
    if path.exists():
        return

    import struct
    import wave
    from array import array

    path.parent.mkdir(exist_ok=True)
    sample_rate = 22050
    bpm = 72
    beat = 60.0 / bpm
    duration = beat * 32
    total = int(sample_rate * duration)
    samples = array("h")

    chords = [
        (261.63, 329.63, 392.00),
        (220.00, 261.63, 329.63),
        (174.61, 220.00, 261.63),
        (196.00, 246.94, 293.66),
    ]
    melody = [
        523.25,
        493.88,
        440.00,
        392.00,
        329.63,
        392.00,
        440.00,
        392.00,
        349.23,
        329.63,
        293.66,
        261.63,
        293.66,
        329.63,
        392.00,
        440.00,
    ]

    for i in range(total):
        t = i / sample_rate
        beat_pos = t / beat
        chord = chords[int(beat_pos // 4) % len(chords)]
        env = 0.75 + 0.25 * math.sin(2 * math.pi * beat_pos)

        pad = 0.0
        for freq in chord:
            pad += math.sin(2 * math.pi * freq * t) * 0.075
            pad += math.sin(2 * math.pi * freq * 2 * t) * 0.018

        note = melody[int(beat_pos * 2) % len(melody)]
        local = (beat_pos * 2) % 1.0
        attack = clamp(local / 0.08, 0, 1)
        release = clamp((1.0 - local) / 0.45, 0, 1)
        bell_env = attack * release
        bell = math.sin(2 * math.pi * note * t) * 0.09 * bell_env
        bell += math.sin(2 * math.pi * note * 2.01 * t) * 0.025 * bell_env

        bass_freq = chord[0] / 2
        bass_env = clamp(1.0 - (beat_pos % 1.0), 0.0, 1.0) ** 2
        bass = math.sin(2 * math.pi * bass_freq * t) * 0.075 * bass_env

        noise = (random.random() * 2 - 1) * 0.004
        value = (pad * env + bell + bass + noise) * 0.75
        samples.append(int(clamp(value, -1.0, 1.0) * 32767))

    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(struct.pack("<" + "h" * len(samples), *samples))


def draw_rect(surface, color, x, y, w, h):
    pygame.draw.rect(surface, color, (int(x), int(y), int(w), int(h)))


def get_scene_rect(window_size):
    window_w, window_h = window_size
    scale = min(window_w / DEFAULT_WIDTH, window_h / DEFAULT_HEIGHT)
    draw_w = max(1, int(DEFAULT_WIDTH * scale))
    draw_h = max(1, int(DEFAULT_HEIGHT * scale))
    return pygame.Rect((window_w - draw_w) // 2, (window_h - draw_h) // 2, draw_w, draw_h)


def get_ui_rects(window_size):
    window_w, window_h = window_size
    return {
        "exit": pygame.Rect(window_w - 56, 12, 44, 32),
        "vol_down": pygame.Rect(18, window_h - 48, 34, 32),
        "vol_bar": pygame.Rect(60, window_h - 37, 124, 10),
        "vol_up": pygame.Rect(194, window_h - 48, 34, 32),
    }


def set_volume(volume):
    volume = clamp(volume, 0.0, 1.0)
    pygame.mixer.music.set_volume(volume)
    return volume


def draw_pixel_scene(surface, tick):
    surface.fill((0, 0, 0))
    horizon = 82
    sway = math.sin(tick * 0.035)
    hair_sway = int(round(sway))
    shimmer = math.sin(tick * 0.055)

    for y in range(BASE_H):
        if y < horizon:
            k = y / horizon
            r = int(238 - 72 * k)
            g = int(112 - 55 * k)
            b = int(80 + 85 * k)
        else:
            k = (y - horizon) / (BASE_H - horizon)
            r = int(44 - 17 * k)
            g = int(51 - 20 * k)
            b = int(80 - 26 * k)
        pygame.draw.line(surface, (r, g, b), (0, y), (BASE_W, y))

    cloud_shift = int(tick * 0.025) % 220
    for cx, cy, w in [(28, 28, 24), (72, 19, 18), (126, 31, 28), (188, 22, 20)]:
        x = (cx - cloud_shift) % 220 - 20
        draw_rect(surface, (244, 153, 116), x, cy, w, 2)
        draw_rect(surface, (255, 184, 129), x + 5, cy - 2, w - 8, 1)
        draw_rect(surface, (180, 91, 103), x + 2, cy + 3, w - 5, 1)

    sun_y = 55 + shimmer * 1.5
    pygame.draw.circle(surface, (255, 202, 116), (154, int(sun_y)), 17)
    pygame.draw.circle(surface, (255, 155, 96), (154, int(sun_y)), 12)

    mountain = [(0, 78), (18, 70), (35, 76), (50, 64), (70, 77), (95, 67), (122, 79), (152, 66), (178, 78), (200, 72), (200, 91), (0, 91)]
    pygame.draw.polygon(surface, (73, 55, 82), mountain)
    pygame.draw.polygon(surface, (94, 63, 88), [(48, 65), (56, 69), (50, 68), (42, 75), (34, 76)])
    pygame.draw.polygon(surface, (106, 67, 88), [(151, 67), (159, 72), (151, 70), (143, 78), (134, 79)])

    for i in range(10):
        y = horizon + i * 5 + int(math.sin(tick * 0.03 + i) * 1)
        color = (164 - i * 8, 82 - i * 4, 78 + i * 5)
        draw_rect(surface, color, 0, y, BASE_W, 2)

    for x in range(0, BASE_W, 9):
        offset = math.sin(tick * 0.028 + x * 0.1)
        width = 3 + (x % 19)
        draw_rect(surface, (238, 145, 98), x, horizon + 8 + offset, width, 1)
        draw_rect(surface, (184, 104, 94), x + 2, horizon + 15 - offset, width + 5, 1)
        draw_rect(surface, (116, 75, 87), x + 4, horizon + 25 + offset, width + 2, 1)

    for i in range(17):
        rx = 121 + i * 3
        ry = int(horizon + 7 + i * 2.2 + math.sin(tick * 0.035 + i) * 1)
        rw = max(2, 27 - i)
        draw_rect(surface, (255, 181 - i * 4, 104 + i * 3), rx - rw // 2, ry, rw, 1)

    for x in range(BASE_W):
        y = int(horizon + 37 + math.sin(x * 0.16 + tick * 0.025) * 2)
        pygame.draw.line(surface, (24, 36, 53), (x, y), (x, BASE_H))

    for x in range(0, BASE_W, 7):
        y = 118 + int(math.sin(x * 0.3 + tick * 0.04) * 2)
        draw_rect(surface, (38, 49, 60), x, y, 5, 1)

    draw_rect(surface, (29, 25, 38), 0, 128, BASE_W, 22)
    draw_rect(surface, (37, 31, 43), 0, 125, BASE_W, 4)
    draw_rect(surface, (19, 19, 28), 0, 142, BASE_W, 8)
    draw_rect(surface, (62, 46, 47), 0, 126, BASE_W, 1)

    for x in range(0, BASE_W, 9):
        blade = int(math.sin(tick * 0.04 + x * 0.5) * 2)
        draw_rect(surface, (25, 47, 43), x, 121 + blade, 2, 9)
        draw_rect(surface, (42, 63, 54), x + 3, 123 - blade, 1, 6)

    girl_x = 82
    girl_y = 78 + int(math.sin(tick * 0.04) * 1)
    dress_shift = int(math.sin(tick * 0.03) * 1)

    shadow = [(girl_x - 5, girl_y + 65), (girl_x + 35, girl_y + 65), (girl_x + 43, girl_y + 69), (girl_x - 14, girl_y + 70)]
    pygame.draw.polygon(surface, (18, 17, 25), shadow)

    draw_rect(surface, (18, 16, 25), girl_x + 6 + hair_sway, girl_y + 11, 21, 38)
    draw_rect(surface, (27, 20, 29), girl_x + 3 + hair_sway, girl_y + 17, 11, 42)
    draw_rect(surface, (37, 27, 34), girl_x + 24 + hair_sway, girl_y + 19, 6, 35)
    draw_rect(surface, (50, 34, 39), girl_x + 11 + hair_sway, girl_y + 9, 12, 3)
    draw_rect(surface, (54, 36, 42), girl_x + 8 + hair_sway, girl_y + 24, 3, 22)
    draw_rect(surface, (24, 19, 28), girl_x + 4 + hair_sway, girl_y + 45, 5, 13)
    draw_rect(surface, (42, 29, 36), girl_x + 27 + hair_sway, girl_y + 34, 4, 19)

    draw_rect(surface, (247, 184, 146), girl_x + 12, girl_y + 4, 10, 13)
    draw_rect(surface, (232, 159, 129), girl_x + 21, girl_y + 8, 4, 6)
    draw_rect(surface, (219, 139, 116), girl_x + 13, girl_y + 16, 8, 3)
    draw_rect(surface, (155, 83, 87), girl_x + 22, girl_y + 13, 2, 1)
    draw_rect(surface, (52, 34, 38), girl_x + 20, girl_y + 8, 2, 1)
    draw_rect(surface, (30, 22, 29), girl_x + 9 + hair_sway, girl_y + 2, 15, 8)
    draw_rect(surface, (24, 19, 28), girl_x + 8 + hair_sway, girl_y + 7, 5, 12)
    draw_rect(surface, (31, 23, 31), girl_x + 21 + hair_sway, girl_y + 6, 4, 11)
    draw_rect(surface, (61, 40, 42), girl_x + 14 + hair_sway, girl_y + 3, 7, 1)

    draw_rect(surface, (70, 51, 74), girl_x + 9, girl_y + 20, 16, 24)
    draw_rect(surface, (104, 68, 88), girl_x + 12, girl_y + 21, 9, 22)
    draw_rect(surface, (54, 42, 62), girl_x + 8, girl_y + 31, 18, 13)
    draw_rect(surface, (120, 76, 93), girl_x + 7 + dress_shift, girl_y + 36, 20, 17)
    draw_rect(surface, (80, 55, 75), girl_x + 9 + dress_shift, girl_y + 48, 16, 5)
    draw_rect(surface, (55, 42, 61), girl_x + 11, girl_y + 44, 4, 17)
    draw_rect(surface, (48, 39, 57), girl_x + 20, girl_y + 44, 4, 17)
    draw_rect(surface, (168, 106, 92), girl_x + 11, girl_y + 61, 4, 2)
    draw_rect(surface, (151, 95, 88), girl_x + 20, girl_y + 61, 4, 2)
    draw_rect(surface, (22, 21, 30), girl_x + 7, girl_y + 63, 9, 3)
    draw_rect(surface, (22, 21, 30), girl_x + 18, girl_y + 63, 9, 3)

    arm_sway = int(math.sin(tick * 0.045 + 1.2) * 1)
    draw_rect(surface, (229, 159, 132), girl_x + 5, girl_y + 23 + arm_sway, 4, 15)
    draw_rect(surface, (187, 111, 106), girl_x + 5, girl_y + 34 + arm_sway, 4, 4)
    draw_rect(surface, (229, 159, 132), girl_x + 25, girl_y + 23 - arm_sway, 4, 14)
    draw_rect(surface, (189, 112, 105), girl_x + 25, girl_y + 34 - arm_sway, 4, 3)

    for i in range(4):
        px = 42 + i * 32 + math.sin(tick * 0.02 + i) * 4
        py = 68 + math.sin(tick * 0.018 + i * 2.4) * 2
        draw_rect(surface, (255, 189, 112), px, py, 2, 1)


async def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("dot music")
    pygame.event.set_allowed(
        [
            pygame.QUIT,
            pygame.KEYDOWN,
            pygame.MOUSEBUTTONDOWN,
            pygame.VIDEORESIZE,
            pygame.WINDOWFOCUSLOST,
            pygame.WINDOWFOCUSGAINED,
        ]
    )
    screen = pygame.display.set_mode((DEFAULT_WIDTH, DEFAULT_HEIGHT), pygame.RESIZABLE)
    clock = pygame.time.Clock()
    canvas = pygame.Surface((BASE_W, BASE_H))

    make_music(MUSIC_PATH)
    pygame.mixer.music.load(str(MUSIC_PATH))
    volume = set_volume(0.55)
    pygame.mixer.music.play(-1)

    running = True
    tick = 0
    font = pygame.font.Font(None, 20)

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                new_w = max(MIN_WIDTH, event.w)
                new_h = max(MIN_HEIGHT, event.h)
                screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_z:
                    running = False
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_UP, pygame.K_RIGHT):
                    volume = set_volume(volume + VOLUME_STEP)
                elif event.key in (pygame.K_MINUS, pygame.K_DOWN, pygame.K_LEFT):
                    volume = set_volume(volume - VOLUME_STEP)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mx, my = event.pos
                    rects = get_ui_rects(screen.get_size())
                    if rects["exit"].collidepoint(mx, my):
                        running = False
                    elif rects["vol_down"].collidepoint(mx, my):
                        volume = set_volume(volume - VOLUME_STEP)
                    elif rects["vol_up"].collidepoint(mx, my):
                        volume = set_volume(volume + VOLUME_STEP)
                    elif rects["vol_bar"].collidepoint(mx, my):
                        bar = rects["vol_bar"]
                        volume = set_volume((mx - bar.left) / bar.width)

        tick += 1
        draw_pixel_scene(canvas, tick)
        screen.fill((12, 13, 22))
        scene_rect = get_scene_rect(screen.get_size())
        scene = pygame.transform.scale(canvas, scene_rect.size)
        screen.blit(scene, scene_rect)

        label = font.render("dot music", True, (255, 222, 170))
        screen.blit(label, (18, 16))
        rects = get_ui_rects(screen.get_size())

        exit_label = font.render("z", True, (255, 221, 188))
        pygame.draw.rect(screen, (47, 39, 55), rects["exit"])
        pygame.draw.rect(screen, (255, 176, 112), rects["exit"], 2)
        screen.blit(exit_label, (rects["exit"].centerx - 4, rects["exit"].centery - 8))

        vol_down = font.render("-", True, (255, 221, 188))
        vol_up = font.render("+", True, (255, 221, 188))
        volume_text = font.render(f"vol {int(volume * 100):3d}%", True, (255, 222, 170))
        pygame.draw.rect(screen, (47, 39, 55), rects["vol_down"])
        pygame.draw.rect(screen, (255, 176, 112), rects["vol_down"], 2)
        pygame.draw.rect(screen, (47, 39, 55), rects["vol_up"])
        pygame.draw.rect(screen, (255, 176, 112), rects["vol_up"], 2)
        screen.blit(vol_down, (rects["vol_down"].centerx - 4, rects["vol_down"].centery - 9))
        screen.blit(vol_up, (rects["vol_up"].centerx - 5, rects["vol_up"].centery - 9))
        pygame.draw.rect(screen, (35, 31, 44), rects["vol_bar"])
        fill_rect = rects["vol_bar"].copy()
        fill_rect.width = int(rects["vol_bar"].width * volume)
        pygame.draw.rect(screen, (255, 176, 112), fill_rect)
        pygame.draw.rect(screen, (255, 221, 188), rects["vol_bar"], 1)
        screen.blit(volume_text, (238, screen.get_height() - 42))

        pygame.display.flip()
        clock.tick(FPS)
        await asyncio.sleep(0)

    pygame.mixer.music.stop()
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
