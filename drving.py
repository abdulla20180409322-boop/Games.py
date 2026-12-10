
import pygame
import random
import math
import sys

pygame.init()

# ---------------- CONFIG ----------------
WIDTH, HEIGHT = 1100, 650
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("TRAP RUNNER - 20 LEVELS")
clock = pygame.time.Clock()

# Colors
BG = (13, 16, 30)
WHITE = (245, 245, 255)
CYAN = (0, 220, 255)
PURPLE = (145, 80, 255)
RED = (255, 65, 90)
GREEN = (70, 255, 160)
DARK = (25, 30, 50)
YELLOW = (255, 210, 65)

font = pygame.font.SysFont("arial", 24, bold=True)
big_font = pygame.font.SysFont("arial", 65, bold=True)
small_font = pygame.font.SysFont("arial", 17)

# ---------------- GAME SETTINGS ----------------
GROUND = 540
PLAYER_W = 35
PLAYER_H = 48
GRAVITY = 0.75
JUMP_POWER = -16

level = 1
deaths = 0
game_state = "menu"

player = pygame.Rect(65, GROUND - PLAYER_H, PLAYER_W, PLAYER_H)
vx = 0
vy = 0
on_ground = False

platforms = []
spikes = []
moving_traps = []
fake_platforms = []
exit_rect = pygame.Rect(1450, GROUND - 85, 45, 85)

camera_x = 0
particles = []
shake = 0
level_time = 0


# ---------------- LEVEL GENERATOR ----------------
def create_level(n):
    global platforms, spikes, moving_traps
    global fake_platforms, exit_rect

    platforms = []
    spikes = []
    moving_traps = []
    fake_platforms = []

    # Ground segments
    for x in range(0, 1600, 200):
        platforms.append(pygame.Rect(x, GROUND, 200, 100))

    # Increasing difficulty
    random.seed(n * 123)

    for i in range(3 + n):
        x = random.randint(250, 1320)
        kind = random.choice(["spike", "hidden", "moving", "fake"])

        if kind == "spike":
            spikes.append(pygame.Rect(x, GROUND - 30, 48, 30))

        elif kind == "hidden":
            spikes.append({
                "rect": pygame.Rect(x, GROUND - 30, 48, 30),
                "hidden": True,
                "trigger": False
            })

        elif kind == "moving":
            moving_traps.append({
                "rect": pygame.Rect(x, GROUND - 25, 65, 25),
                "base": x,
                "speed": random.choice([2, 3, 4]),
                "phase": random.random() * 6
            })

        elif kind == "fake":
            fake_platforms.append({
                "rect": pygame.Rect(x, GROUND - 100, 100, 15),
                "timer": 0,
                "broken": False
            })

    # Floating platforms
    for i in range(min(3 + n // 3, 9)):
        x = 300 + i * 145
        y = random.choice([390, 420, 455])
        platforms.append(pygame.Rect(x, y, 100, 18))

    # Exit
    exit_rect = pygame.Rect(1480, GROUND - 85, 45, 85)

    random.seed()


# ---------------- DRAWING ----------------
def draw_text(text, font_obj, color, x, y, center=False):
    image = font_obj.render(str(text), True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(image, rect)


def draw_background():
    screen.fill(BG)

    # Gradient-style horizontal bands
    for y in range(0, HEIGHT, 5):
        shade = 16 + int(y / HEIGHT * 12)
        pygame.draw.rect(screen, (shade, shade, shade + 18),
                         (0, y, WIDTH, 5))

    # Stars
    for i in range(45):
        x = (i * 173) % WIDTH
        y = (i * 91) % 400
        pygame.draw.circle(screen, (65, 75, 110), (x, y), 2)

    # Background buildings
    for i in range(15):
        x = i * 100 - int(camera_x * 0.3) % 100
        h = 100 + (i * 37) % 130
        pygame.draw.rect(screen, (20, 25, 45),
                         (x, GROUND - h, 65, h))


def draw_platform(rect):
    r = rect.move(-camera_x, 0)
    pygame.draw.rect(screen, DARK, r, border_radius=5)
    pygame.draw.rect(screen, CYAN, (r.x, r.y, r.width, 5),
                     border_radius=3)
    pygame.draw.rect(screen, (55, 65, 95), r, 2,
                     border_radius=5)


def draw_spike(rect):
    x = rect.x - camera_x
    y = rect.y
    for i in range(3):
        px = x + i * 16
        points = [(px, y + 30), (px + 8, y), (px + 16, y + 30)]
        pygame.draw.polygon(screen, RED, points)
        pygame.draw.polygon(screen, WHITE, points, 1)


def draw_player():
    x = player.x - camera_x
    pygame.draw.rect(screen, (0, 0, 0), (x + 3, player.y + 5, 35, 48),
                     border_radius=9)
    pygame.draw.rect(screen, CYAN, (x, player.y, 35, 48),
                     border_radius=9)
    pygame.draw.rect(screen, WHITE, (x + 5, player.y + 7, 25, 12),
                     border_radius=5)
    pygame.draw.circle(screen, BG, (x + 12, player.y + 14), 3)
    pygame.draw.circle(screen, BG, (x + 24, player.y + 14), 3)
    pygame.draw.rect(screen, PURPLE,
                     (x + 7, player.y + 32, 21, 6),
                     border_radius=3)


def draw_exit():
    r = exit_rect.move(-camera_x, 0)
    pygame.draw.rect(screen, GREEN, r, border_radius=7)
    pygame.draw.rect(screen, WHITE, r, 3, border_radius=7)
    draw_text("EXIT", small_font, BG, r.centerx, r.centery,
              center=True)


def draw_hud():
    pygame.draw.rect(screen, (25, 30, 55), (20, 18, 310, 55),
                     border_radius=12)
    draw_text(f"LEVEL {level}/20", font, CYAN, 38, 32)
    draw_text(f"DEATHS: {deaths}", font, WHITE, 190, 32)

    # Progress bar
    pygame.draw.rect(screen, DARK, (WIDTH - 240, 30, 200, 15),
                     border_radius=8)
    pygame.draw.rect(screen, CYAN,
                     (WIDTH - 240, 30, int(200 * player.x / 1525), 15),
                     border_radius=8)


# ---------------- RESET ----------------
def reset_player():
    global vx, vy, on_ground, camera_x
    player.x = 65
    player.y = GROUND - PLAYER_H
    vx = 0
    vy = 0
    on_ground = False
    camera_x = 0


def start_level():
    create_level(level)
    reset_player()


# ---------------- MENU ----------------
def draw_menu():
    draw_background()

    draw_text("TRAP RUNNER", big_font, CYAN,
              WIDTH // 2, 190, True)
    draw_text("THE FLOOR IS NOT YOUR FRIEND",
              font, WHITE, WIDTH // 2, 265, True)

    pygame.draw.rect(screen, PURPLE,
                     (WIDTH // 2 - 145, 340, 290, 70),
                     border_radius=15)
    draw_text("START GAME", font, WHITE,
              WIDTH // 2, 375, True)

    draw_text("PRESS ENTER TO PLAY",
              small_font, GREEN, WIDTH // 2, 455, True)
    draw_text("A/D or ARROWS = MOVE     SPACE = JUMP",
              small_font, WHITE, WIDTH // 2, 510, True)


# ---------------- GAME LOOP ----------------
create_level(level)
running = True
animation = 0

while running:
    dt = clock.tick(FPS) / 1000
    animation += dt

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                if game_state in ["menu", "dead", "won"]:
                    if game_state == "won":
                        level = 1
                        deaths = 0
                    game_state = "playing"
                    start_level()

            if event.key == pygame.K_r:
                if game_state == "playing":
                    start_level()

            if event.key == pygame.K_SPACE and game_state == "playing":
                if on_ground:
                    vy = JUMP_POWER
                    on_ground = False

    # ---------------- MENU ----------------
    if game_state == "menu":
        draw_menu()

    # ---------------- PLAYING ----------------
    elif game_state == "playing":

        keys = pygame.key.get_pressed()

        vx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            vx = -6
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            vx = 6

        # Horizontal movement
        player.x += int(vx)

        # Screen boundaries
        player.x = max(0, min(player.x, 1550))

        # Gravity
        vy += GRAVITY
        vy = min(vy, 18)

        old_bottom = player.bottom
        player.y += int(vy)
        on_ground = False

        # Platform collisions
        for platform in platforms:
            if player.colliderect(platform):
                if vy >= 0 and old_bottom <= platform.top + 10:
                    player.bottom = platform.top
                    vy = 0
                    on_ground = True
                elif vy < 0:
                    player.top = platform.bottom
                    vy = 0

        # Hidden spikes activate near player
        for trap in spikes:
            if isinstance(trap, dict):
                rect = trap["rect"]
                if abs(player.centerx - rect.centerx) < 100:
                    trap["trigger"] = True

                if trap["trigger"]:
                    draw_spike(rect)

                if trap["trigger"] and player.colliderect(rect):
                    game_state = "dead"

            else:
                if player.colliderect(trap):
                    game_state = "dead"

        # Moving traps
        for trap in moving_traps:
            rect = trap["rect"]
            rect.x = trap["base"] + int(
                math.sin(animation * trap["speed"] + trap["phase"]) * 75
            )

            if player.colliderect(rect):
                game_state = "dead"

        # Fake platforms
        for item in fake_platforms:
            rect = item["rect"]

            if not item["broken"] and player.colliderect(rect):
                if vy >= 0 and old_bottom <= rect.top + 10:
                    player.bottom = rect.top
                    vy = 0
                    on_ground = True
                    item["timer"] += dt

                    if item["timer"] > 0.45:
                        item["broken"] = True

        # Falling out of world
        if player.top > HEIGHT:
            game_state = "dead"

        # Goal
        if player.colliderect(exit_rect):
            if level < 20:
                level += 1
                start_level()
            else:
                game_state = "won"

        # Camera
        camera_x = max(0, min(player.centerx - WIDTH // 2, 600))

        # Drawing
        draw_background()

        for p in platforms:
            draw_platform(p)

        for trap in spikes:
            if isinstance(trap, dict):
                if trap["trigger"]:
                    draw_spike(trap["rect"])
            else:
                draw_spike(trap)

        for trap in moving_traps:
            r = trap["rect"].move(-camera_x, 0)
            pygame.draw.rect(screen, RED, r, border_radius=8)
            pygame.draw.rect(screen, WHITE, r, 2, border_radius=8)

        for item in fake_platforms:
            if not item["broken"]:
                draw_platform(item["rect"])

        draw_exit()
        draw_player()
        draw_hud()

        draw_text("R = RESTART", small_font, WHITE,
                  WIDTH - 160, HEIGHT - 35)

    # ---------------- DEAD ----------------
    elif game_state == "dead":
        draw_background()
        draw_text("LEVEL FAILED!", big_font, RED,
                  WIDTH // 2, 235, True)
        draw_text("A TRAP GOT YOU!", font, WHITE,
                  WIDTH // 2, 320, True)
        draw_text("PRESS ENTER TO TRY AGAIN",
                  font, CYAN, WIDTH // 2, 390, True)
        deaths += 1

        # Prevent repeated death counting
        game_state = "dead_wait"

    elif game_state == "dead_wait":
        draw_background()
        draw_text("LEVEL FAILED!", big_font, RED,
                  WIDTH // 2, 235, True)
        draw_text("PRESS ENTER TO TRY AGAIN",
                  font, CYAN, WIDTH // 2, 350, True)

        if any(e.type == pygame.KEYDOWN and
               e.key == pygame.K_RETURN for e in pygame.event.get()):
            game_state = "playing"
            start_level()

    # ---------------- WIN ----------------
    elif game_state == "won":
        draw_background()
        draw_text("YOU ARE THE CHAMPION!",
                  big_font, GREEN, WIDTH // 2, 230, True)
        draw_text("ALL 20 LEVELS COMPLETED",
                  font, WHITE, WIDTH // 2, 320, True)
        draw_text("PRESS ENTER TO PLAY AGAIN",
                  font, CYAN, WIDTH // 2, 400, True)

    pygame.display.flip()

pygame.quit()
sys.exit()

