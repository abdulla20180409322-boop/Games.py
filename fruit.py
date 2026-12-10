
import pygame
import random
import math
import json
import os

pygame.init()

# ---------------- SETTINGS ----------------
WIDTH, HEIGHT = 1000, 700
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("FRUIT SLICE PRO")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("arial", 28, bold=True)
BIG_FONT = pygame.font.SysFont("arial", 65, bold=True)
SMALL_FONT = pygame.font.SysFont("arial", 20, bold=True)

WHITE = (255, 255, 255)
BLACK = (10, 10, 25)

# ---------------- HIGH SCORE ----------------
HIGH_FILE = "fruit_highscore.json"

def load_highscore():
    try:
        with open(HIGH_FILE, "r") as file:
            return json.load(file).get("highscore", 0)
    except:
        return 0

def save_highscore(score):
    try:
        with open(HIGH_FILE, "w") as file:
            json.dump({"highscore": score}, file)
    except:
        pass

highscore = load_highscore()

# ---------------- BACKGROUND ----------------
background = pygame.Surface((WIDTH, HEIGHT))

for y in range(HEIGHT):
    ratio = y / HEIGHT
    color = (
        int(10 + 15 * ratio),
        int(15 + 20 * ratio),
        int(45 + 45 * ratio)
    )
    pygame.draw.line(background, color, (0, y), (WIDTH, y))

# Decorative stars
stars = [
    (random.randint(0, WIDTH), random.randint(0, HEIGHT),
     random.randint(1, 3))
    for _ in range(100)
]

# ---------------- FRUITS ----------------
FRUIT_TYPES = [
    {"name": "WATERMELON", "color": (30, 200, 90),
     "inside": (255, 65, 100)},
    {"name": "ORANGE", "color": (255, 145, 25),
     "inside": (255, 205, 65)},
    {"name": "APPLE", "color": (220, 40, 55),
     "inside": (255, 190, 170)},
    {"name": "KIWI", "color": (130, 190, 55),
     "inside": (210, 240, 110)},
    {"name": "BLUEBERRY", "color": (75, 90, 220),
     "inside": (160, 170, 255)}
]

class Fruit:
    def __init__(self, x, y, fruit_type):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-3.5, 3.5)
        self.vy = random.uniform(-17, -12)
        self.radius = random.randint(27, 39)
        self.type = fruit_type
        self.sliced = False
        self.rotation = random.randint(0, 360)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.32
        self.rotation += self.vx * 1.5

    def draw(self, surface):
        data = FRUIT_TYPES[self.type]
        x, y = int(self.x), int(self.y)
        r = self.radius

        # Shadow
        pygame.draw.ellipse(
            surface, (5, 8, 20),
            (x-r, y+r-5, r*2, 13)
        )

        # Fruit body
        pygame.draw.circle(surface, data["color"], (x, y), r)
        pygame.draw.circle(
            surface, tuple(min(255, c+35) for c in data["color"]),
            (x-r//4, y-r//4), r-7
        )

        # Inner fruit
        pygame.draw.circle(
            surface, data["inside"], (x, y), r-9
        )

        pygame.draw.circle(
            surface, (255, 255, 255),
            (x-r//3, y-r//3), 5
        )

        # Seeds
        if self.type in (0, 3):
            for angle in range(0, 360, 60):
                sx = x + int(math.cos(math.radians(angle)) * r * 0.4)
                sy = y + int(math.sin(math.radians(angle)) * r * 0.4)
                pygame.draw.ellipse(
                    surface, (35, 35, 40),
                    (sx-2, sy-4, 4, 8)
                )

        # Stem
        if self.type in (1, 2):
            pygame.draw.line(
                surface, (75, 180, 75),
                (x, y-r+4), (x+5, y-r-10), 5
            )

# ---------------- BOMBS ----------------
class Bomb:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-16, -12)
        self.radius = 34

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.32

    def draw(self, surface):
        x, y = int(self.x), int(self.y)

        pygame.draw.circle(surface, (25, 25, 35),
                           (x, y), self.radius)
        pygame.draw.circle(surface, (85, 85, 100),
                           (x-8, y-9), 10)
        pygame.draw.line(
            surface, (230, 170, 50),
            (x+15, y-25), (x+25, y-40), 6
        )
        pygame.draw.circle(surface, (255, 90, 20),
                           (x+26, y-41), 6)

# ---------------- PARTICLES ----------------
particles = []

class Particle:
    def __init__(self, x, y, color):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-5, 5)
        self.vy = random.uniform(-7, 3)
        self.life = 35
        self.color = color
        self.size = random.randint(3, 7)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2
        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            pygame.draw.circle(
                surface, self.color,
                (int(self.x), int(self.y)),
                max(1, self.size * self.life // 35)
            )

def make_particles(x, y, color):
    for _ in range(18):
        particles.append(Particle(x, y, color))

# ---------------- GAME VARIABLES ----------------
fruits = []
bombs = []
score = 0
lives = 3
combo = 0
best_combo = 0

state = "menu"
spawn_timer = 0
mouse_down = False
trail = []
game_time = 0

# ---------------- HELPERS ----------------
def draw_text(text, font, color, x, y, center=True):
    image = font.render(str(text), True, color)
    rect = image.get_rect()

    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)

    screen.blit(image, rect)

def distance_to_segment(px, py, ax, ay, bx, by):
    dx = bx - ax
    dy = by - ay

    if dx == 0 and dy == 0:
        return math.hypot(px-ax, py-ay)

    t = ((px-ax)*dx + (py-ay)*dy) / (dx*dx + dy*dy)
    t = max(0, min(1, t))

    closest_x = ax + t*dx
    closest_y = ay + t*dy

    return math.hypot(px-closest_x, py-closest_y)

def start_game():
    global score, lives, combo, best_combo
    global fruits, bombs, particles, spawn_timer
    global game_time, state, trail

    score = 0
    lives = 3
    combo = 0
    best_combo = 0
    fruits = []
    bombs = []
    particles = []
    trail = []
    spawn_timer = 0
    game_time = 0
    state = "playing"

def spawn_group():
    count = random.randint(1, 3)

    for _ in range(count):
        x = random.randint(100, WIDTH-100)
        fruit = Fruit(
            x, HEIGHT+20,
            random.randrange(len(FRUIT_TYPES))
        )
        fruits.append(fruit)

    # Bomb chance increases slightly with time
    if random.random() < min(0.15 + game_time / 1200, 0.35):
        bombs.append(Bomb(
            random.randint(100, WIDTH-100),
            HEIGHT+20
        ))

def end_game():
    global state, highscore

    state = "gameover"

    if score > highscore:
        highscore = score
        save_highscore(highscore)

def draw_button(text, rect, color):
    pygame.draw.rect(screen, color, rect, border_radius=15)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=15)
    draw_text(text, FONT, WHITE, rect.centerx, rect.centery)

# ---------------- MAIN LOOP ----------------
running = True
previous_mouse = None

while running:
    clock.tick(FPS)

    # Background
    screen.blit(background, (0, 0))

    for sx, sy, size in stars:
        pygame.draw.circle(
            screen, (110, 130, 190),
            (sx, sy), size
        )

    # Events
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_SPACE:
                if state == "menu" or state == "gameover":
                    start_game()
                elif state == "playing":
                    state = "paused"
                elif state == "paused":
                    state = "playing"

            if event.key == pygame.K_r and state == "gameover":
                start_game()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_down = True
                previous_mouse = event.pos

                if state == "menu" or state == "gameover":
                    start_game()

                elif state == "paused":
                    state = "playing"

        if event.type == pygame.MOUSEBUTTONUP:
            mouse_down = False
            previous_mouse = None

    # ---------------- PLAYING ----------------
    if state == "playing":
        game_time += 1
        spawn_timer += 1

        if spawn_timer > max(24, 65-game_time//250):
            spawn_group()
            spawn_timer = 0

        # Slice detection
        if mouse_down:
            current_mouse = pygame.mouse.get_pos()

            if previous_mouse:
                ax, ay = previous_mouse
                bx, by = current_mouse

                for fruit in fruits[:]:
                    distance = distance_to_segment(
                        fruit.x, fruit.y, ax, ay, bx, by
                    )

                    if distance < fruit.radius + 9:
                        fruits.remove(fruit)

                        score += 10
                        combo += 1
                        best_combo = max(best_combo, combo)

                        make_particles(
                            fruit.x, fruit.y,
                            FRUIT_TYPES[fruit.type]["inside"]
                        )

                for bomb in bombs:
                    distance = distance_to_segment(
                        bomb.x, bomb.y, ax, ay, bx, by
                    )

                    if distance < bomb.radius + 10:
                        make_particles(
                            bomb.x, bomb.y, (255, 70, 20)
                        )
                        end_game()
                        break

            previous_mouse = current_mouse
            trail.append(current_mouse)
            trail = trail[-15:]

        # Fruit updates
        missed = []

        for fruit in fruits:
            fruit.update()

            if fruit.y > HEIGHT + 60:
                missed.append(fruit)

        for fruit in missed:
            fruits.remove(fruit)
            lives -= 1
            combo = 0

        # Bomb updates
        for bomb in bombs:
            bomb.update()

        bombs = [b for b in bombs if b.y < HEIGHT+70]

        # Particle updates
        for particle in particles:
            particle.update()

        particles = [p for p in particles if p.life > 0]

        if lives <= 0:
            end_game()

    # ---------------- DRAW OBJECTS ----------------
    for fruit in fruits:
        fruit.draw(screen)

    for bomb in bombs:
        bomb.draw(screen)

    for particle in particles:
        particle.draw(screen)

    # Slice trail
    if len(trail) > 1:
        for i in range(1, len(trail)):
            alpha_width = max(1, 10 - i//2)
            pygame.draw.line(
                screen, (70, 230, 255),
                trail[i-1], trail[i],
                alpha_width
            )

    # ---------------- HUD ----------------
    if state in ("playing", "paused"):
        draw_text(f"SCORE: {score}", FONT, WHITE, 110, 35)
        draw_text(f"BEST: {highscore}", FONT, (255, 210, 70),
                  WIDTH//2, 35)
        draw_text(f"LIVES: {'♥ ' * lives}", FONT,
                  (255, 80, 100), WIDTH-130, 35)

        if combo >= 2:
            draw_text(
                f"{combo}x COMBO!",
                BIG_FONT, (255, 210, 70),
                WIDTH//2, 125
            )

    # ---------------- MENU ----------------
    if state == "menu":
        draw_text("FRUIT SLICE", BIG_FONT,
                  (80, 230, 255), WIDTH//2, 200)
        draw_text("PRO EDITION", FONT,
                  (255, 200, 70), WIDTH//2, 265)

        draw_text("Slice fruits. Avoid bombs!",
                  FONT, WHITE, WIDTH//2, 345)

        draw_button(
            "START GAME",
            pygame.Rect(WIDTH//2-130, 410, 260, 65),
            (25, 145, 190)
        )

        draw_text("SPACE or CLICK to start",
                  SMALL_FONT, WHITE, WIDTH//2, 510)

        draw_text("ESC = EXIT",
                  SMALL_FONT, (160, 170, 200),
                  WIDTH//2, 550)

    # ---------------- PAUSE ----------------
    if state == "paused":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        screen.blit(overlay, (0, 0))

        draw_text("PAUSED", BIG_FONT,
                  (255, 210, 70), WIDTH//2, 290)
        draw_text("SPACE or CLICK to continue",
                  FONT, WHITE, WIDTH//2, 375)

    # ---------------- GAME OVER ----------------
    if state == "gameover":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        screen.blit(overlay, (0, 0))

        draw_text("GAME OVER", BIG_FONT,
                  (255, 75, 90), WIDTH//2, 220)

        draw_text(f"YOUR SCORE: {score}",
                  FONT, WHITE, WIDTH//2, 320)

        draw_text(f"HIGH SCORE: {highscore}",
                  FONT, (255, 210, 70), WIDTH//2, 370)

        draw_button(
            "PLAY AGAIN",
            pygame.Rect(WIDTH//2-130, 440, 260, 65),
            (25, 145, 190)
        )

        draw_text("CLICK or SPACE to restart",
                  SMALL_FONT, WHITE, WIDTH//2, 535)

    pygame.display.flip()

pygame.quit()
