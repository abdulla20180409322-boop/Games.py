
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
pygame.display.set_caption("FLAPPY BIRD PRO")
clock = pygame.time.Clock()

# COLORS
WHITE = (255, 255, 255)
SKY = (85, 190, 245)
DARK_BLUE = (30, 100, 180)
GREEN = (55, 190, 75)
DARK_GREEN = (25, 130, 55)
YELLOW = (255, 210, 40)
ORANGE = (255, 135, 30)

# FONTS
title_font = pygame.font.SysFont("arial", 65, bold=True)
big_font = pygame.font.SysFont("arial", 48, bold=True)
font = pygame.font.SysFont("arial", 30, bold=True)
small_font = pygame.font.SysFont("arial", 21)

# GAME SETTINGS
GROUND_Y = 620
BIRD_X = 220
BIRD_SIZE = 22

GRAVITY = 0.42
JUMP_POWER = -8.5
PIPE_WIDTH = 90
PIPE_GAP = 190
PIPE_SPEED = 4

# HIGH SCORE
HIGH_FILE = "flappy_highscore.json"

def load_highscore():
    try:
        with open(HIGH_FILE, "r") as f:
            return json.load(f).get("highscore", 0)
    except:
        return 0

def save_highscore(score):
    try:
        with open(HIGH_FILE, "w") as f:
            json.dump({"highscore": score}, f)
    except:
        pass

highscore = load_highscore()

# ---------------- BACKGROUND ----------------

background = pygame.Surface((WIDTH, HEIGHT))

for y in range(HEIGHT):
    ratio = y / HEIGHT
    color = (
        int(90 - ratio * 30),
        int(195 - ratio * 35),
        int(250 - ratio * 25)
    )
    pygame.draw.line(background, color, (0, y), (WIDTH, y))

# Clouds
clouds = []

for i in range(8):
    clouds.append([
        random.randint(0, WIDTH),
        random.randint(50, 300),
        random.randint(35, 65),
        random.uniform(0.5, 1.2)
    ])

# ---------------- BIRD ----------------

def create_bird():
    bird = pygame.Surface((65, 55), pygame.SRCALPHA)

    # Tail
    pygame.draw.polygon(
        bird, ORANGE,
        [(12, 28), (0, 18), (3, 35)]
    )

    # Body
    pygame.draw.ellipse(
        bird, YELLOW,
        (10, 8, 43, 36)
    )

    # Belly
    pygame.draw.ellipse(
        bird, (255, 235, 130),
        (22, 25, 27, 16)
    )

    # Wing
    pygame.draw.ellipse(
        bird, (235, 155, 20),
        (17, 24, 25, 15)
    )

    # Eye
    pygame.draw.circle(bird, WHITE, (43, 18), 9)
    pygame.draw.circle(bird, (20, 30, 40), (46, 18), 4)

    # Beak
    pygame.draw.polygon(
        bird, ORANGE,
        [(49, 27), (65, 31), (49, 36)]
    )

    return bird

bird_image = create_bird()

# ---------------- GAME VARIABLES ----------------

bird_y = HEIGHT // 2
bird_velocity = 0
bird_angle = 0

pipes = []
particles = []

score = 0
state = "menu"

ground_offset = 0
frame = 0

# ---------------- FUNCTIONS ----------------

def draw_text(text, font, color, x, y):
    image = font.render(str(text), True, color)
    rect = image.get_rect(center=(x, y))
    screen.blit(image, rect)


def draw_cloud(x, y, size):
    pygame.draw.circle(
        screen, WHITE,
        (int(x), int(y)), size // 2
    )
    pygame.draw.circle(
        screen, WHITE,
        (int(x + size * 0.35), int(y - 12)),
        size // 2
    )
    pygame.draw.circle(
        screen, WHITE,
        (int(x + size * 0.7), int(y)),
        size // 2
    )
    pygame.draw.ellipse(
        screen, WHITE,
        (x-size//2, y-5, size*1.5, size//2)
    )


def draw_background():
    screen.blit(background, (0, 0))

    # Sun
    pygame.draw.circle(
        screen, (255, 235, 120),
        (830, 110), 55
    )

    # Clouds
    for cloud in clouds:
        draw_cloud(cloud[0], cloud[1], cloud[2])

        cloud[0] -= cloud[3]

        if cloud[0] < -150:
            cloud[0] = WIDTH + 100
            cloud[1] = random.randint(50, 300)


def draw_pipe(pipe):
    x = int(pipe["x"])
    gap_y = pipe["gap_y"]

    top_height = gap_y - PIPE_GAP // 2
    bottom_y = gap_y + PIPE_GAP // 2

    # Top pipe
    top_rect = pygame.Rect(
        x, 0, PIPE_WIDTH, top_height
    )

    pygame.draw.rect(
        screen, DARK_GREEN, top_rect
    )

    pygame.draw.rect(
        screen, GREEN,
        (x+7, 0, PIPE_WIDTH-18, top_height)
    )

    pygame.draw.rect(
        screen, (120, 240, 120),
        (x+15, 0, 9, top_height)
    )

    # Top cap
    pygame.draw.rect(
        screen, DARK_GREEN,
        (x-7, top_height-27, PIPE_WIDTH+14, 27),
        border_radius=5
    )

    pygame.draw.rect(
        screen, GREEN,
        (x-2, top_height-25, PIPE_WIDTH+4, 17),
        border_radius=4
    )

    # Bottom pipe
    bottom_rect = pygame.Rect(
        x, bottom_y, PIPE_WIDTH, GROUND_Y-bottom_y
    )

    pygame.draw.rect(
        screen, DARK_GREEN, bottom_rect
    )

    pygame.draw.rect(
        screen, GREEN,
        (x+7, bottom_y, PIPE_WIDTH-18,
         GROUND_Y-bottom_y)
    )

    pygame.draw.rect(
        screen, (120, 240, 120),
        (x+15, bottom_y, 9,
         GROUND_Y-bottom_y)
    )

    # Bottom cap
    pygame.draw.rect(
        screen, DARK_GREEN,
        (x-7, bottom_y, PIPE_WIDTH+14, 27),
        border_radius=5
    )

    pygame.draw.rect(
        screen, GREEN,
        (x-2, bottom_y+5, PIPE_WIDTH+4, 17),
        border_radius=4
    )


def draw_ground():
    global ground_offset

    pygame.draw.rect(
        screen, (220, 190, 95),
        (0, GROUND_Y, WIDTH, HEIGHT-GROUND_Y)
    )

    pygame.draw.rect(
        screen, (80, 190, 65),
        (0, GROUND_Y, WIDTH, 18)
    )

    # Moving ground pattern
    for x in range(-40, WIDTH+40, 40):
        pygame.draw.line(
            screen, (180, 140, 65),
            (x-ground_offset, GROUND_Y+22),
            (x+25-ground_offset, HEIGHT),
            3
        )

    ground_offset = (ground_offset + 4) % 40


def draw_bird():
    rotated = pygame.transform.rotate(
        bird_image, bird_angle
    )

    rect = rotated.get_rect(
        center=(BIRD_X, int(bird_y))
    )

    screen.blit(rotated, rect)


def create_particles(x, y):
    for _ in range(25):
        particles.append([
            x, y,
            random.uniform(-4, 4),
            random.uniform(-5, 3),
            random.randint(15, 30)
        ])


def update_particles():
    for p in particles[:]:
        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 1

        if p[4] <= 0:
            particles.remove(p)


def draw_particles():
    for p in particles:
        pygame.draw.circle(
            screen, YELLOW,
            (int(p[0]), int(p[1])),
            max(1, p[4]//6)
        )


def add_pipe():
    gap_y = random.randint(230, 430)

    pipes.append({
        "x": WIDTH + 50,
        "gap_y": gap_y,
        "passed": False
    })


def reset_game():
    global bird_y, bird_velocity, bird_angle
    global pipes, score, state, particles

    bird_y = HEIGHT // 2
    bird_velocity = 0
    bird_angle = 0

    pipes = []
    particles = []
    score = 0

    add_pipe()
    state = "playing"


def game_over():
    global state, highscore

    state = "gameover"

    create_particles(BIRD_X, bird_y)

    if score > highscore:
        highscore = score
        save_highscore(score)


# ---------------- MAIN LOOP ----------------

running = True

while running:

    clock.tick(FPS)
    frame += 1

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_SPACE:
                if state == "menu":
                    reset_game()

                elif state == "playing":
                    bird_velocity = JUMP_POWER

                elif state == "gameover":
                    reset_game()

            if event.key == pygame.K_r and state == "gameover":
                reset_game()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:

                if state == "menu":
                    reset_game()

                elif state == "playing":
                    bird_velocity = JUMP_POWER

                elif state == "gameover":
                    reset_game()

    # ---------------- BACKGROUND ----------------

    draw_background()

    # ---------------- PLAYING ----------------

    if state == "playing":

        # Bird physics
        bird_velocity += GRAVITY
        bird_y += bird_velocity

        bird_angle = max(
            -25, min(75, bird_velocity * 4)
        )

        # Spawn pipes
        if not pipes or pipes[-1]["x"] < WIDTH - 350:
            add_pipe()

        # Move pipes
        for pipe in pipes:
            pipe["x"] -= PIPE_SPEED

            if not pipe["passed"] and pipe["x"]+PIPE_WIDTH < BIRD_X:
                score += 1
                pipe["passed"] = True

        pipes = [
            p for p in pipes
            if p["x"] > -PIPE_WIDTH-30
        ]

        # Bird collision rectangle
        bird_rect = pygame.Rect(
            BIRD_X-17, int(bird_y)-14, 34, 28
        )

        # Pipe collision
        for pipe in pipes:

            x = int(pipe["x"])
            gap = pipe["gap_y"]

            top_rect = pygame.Rect(
                x, 0, PIPE_WIDTH,
                gap-PIPE_GAP//2
            )

            bottom_rect = pygame.Rect(
                x, gap+PIPE_GAP//2,
                PIPE_WIDTH,
                GROUND_Y-(gap+PIPE_GAP//2)
            )

            if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bottom_rect):
                game_over()

        # Ground and sky collision
        if bird_y > GROUND_Y-15 or bird_y < 0:
            game_over()

    # ---------------- DRAW PIPES ----------------

    for pipe in pipes:
        draw_pipe(pipe)

    # ---------------- DRAW BIRD ----------------

    if state != "gameover":
        draw_bird()

    # ---------------- GROUND ----------------

    draw_ground()

    # ---------------- PARTICLES ----------------

    update_particles()
    draw_particles()

    # ---------------- SCORE ----------------

    if state == "playing":
        draw_text(
            score, big_font, WHITE,
            WIDTH//2, 75
        )

        draw_text(
            f"BEST: {highscore}",
            small_font, WHITE,
            WIDTH-100, 35
        )

    # ---------------- MENU ----------------

    if state == "menu":

        draw_text(
            "FLAPPY BIRD",
            title_font, WHITE,
            WIDTH//2, 220
        )

        draw_text(
            "PRO EDITION",
            font, YELLOW,
            WIDTH//2, 290
        )

        draw_bird()

        draw_text(
            "PRESS SPACE OR CLICK TO FLY",
            font, WHITE,
            WIDTH//2, 420
        )

        draw_text(
            f"HIGH SCORE: {highscore}",
            small_font, WHITE,
            WIDTH//2, 480
        )

    # ---------------- GAME OVER ----------------

    if state == "gameover":

        overlay = pygame.Surface(
            (WIDTH, HEIGHT), pygame.SRCALPHA
        )
        overlay.fill((0, 0, 0, 145))
        screen.blit(overlay, (0, 0))

        draw_text(
            "GAME OVER",
            title_font, (255, 90, 80),
            WIDTH//2, 230
        )

        draw_text(
            f"YOUR SCORE: {score}",
            font, WHITE,
            WIDTH//2, 330
        )

        draw_text(
            f"BEST SCORE: {highscore}",
            font, YELLOW,
            WIDTH//2, 385
        )

        draw_text(
            "PRESS SPACE TO RESTART",
            small_font, WHITE,
            WIDTH//2, 465
        )

        draw_text(
            "OR PRESS R",
            small_font, WHITE,
            WIDTH//2, 505
        )

    pygame.display.flip()

pygame.quit()
