
import pygame
import random
import sys
import copy
import time

pygame.init()

# =====================================================
# ULTIMATE SUDOKU PRO - SETTINGS
# =====================================================

WIDTH, HEIGHT = 1000, 820
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("ULTIMATE SUDOKU PRO")

clock = pygame.time.Clock()
FPS = 60

# Colors
BG = (10, 13, 29)
PANEL = (20, 26, 49)
PANEL2 = (27, 35, 64)
WHITE = (240, 245, 255)
MUTED = (135, 150, 185)
BLUE = (45, 145, 255)
CYAN = (0, 225, 255)
PURPLE = (155, 95, 255)
GREEN = (55, 225, 155)
RED = (255, 80, 105)
YELLOW = (255, 205, 90)
GRID = (65, 85, 125)
SELECT = (39, 75, 120)

# Fonts
TITLE = pygame.font.SysFont("arial", 43, bold=True)
BIG = pygame.font.SysFont("arial", 32, bold=True)
MED = pygame.font.SysFont("arial", 23, bold=True)
SMALL = pygame.font.SysFont("arial", 17)
NUMBER = pygame.font.SysFont("arial", 30, bold=True)
NOTE_FONT = pygame.font.SysFont("arial", 12)

# Board
CELL = 60
BOARD_X = 45
BOARD_Y = 150
BOARD_SIZE = CELL * 9

# Game states
MENU = "menu"
PLAYING = "playing"
PAUSED = "paused"
WON = "won"

state = MENU
difficulty = "EASY"

# =====================================================
# BUTTON CLASS
# =====================================================

class Button:

    def __init__(self, x, y, w, h, text, color=BLUE):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color

    def draw(self):
        mouse = pygame.mouse.get_pos()
        hover = self.rect.collidepoint(mouse)

        color = tuple(min(255, c + 25) for c in self.color) if hover else self.color

        pygame.draw.rect(
            screen, color, self.rect,
            border_radius=12
        )

        if hover:
            pygame.draw.rect(
                screen, CYAN, self.rect,
                2, border_radius=12
            )

        text = SMALL.render(self.text, True, WHITE)
        screen.blit(text, text.get_rect(center=self.rect.center))

    def clicked(self, pos):
        return self.rect.collidepoint(pos)


# =====================================================
# SUDOKU GENERATOR
# =====================================================

def pattern(r, c):
    return (3 * (r % 3) + r // 3 + c) % 9


def generate_solution():

    base = 3
    groups = range(base)

    rows = [
        g * base + r
        for g in random.sample(list(groups), base)
        for r in random.sample(list(groups), base)
    ]

    cols = [
        g * base + c
        for g in random.sample(list(groups), base)
        for c in random.sample(list(groups), base)
    ]

    nums = random.sample(range(1, 10), 9)

    board = [
        [nums[pattern(r, c)] for c in cols]
        for r in rows
    ]

    return board


def generate_puzzle(level):

    solution = generate_solution()
    puzzle = copy.deepcopy(solution)

    remove = {
        "EASY": 35,
        "MEDIUM": 43,
        "HARD": 50,
        "EXPERT": 55
    }

    cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(cells)

    for r, c in cells[:remove[level]]:
        puzzle[r][c] = 0

    return puzzle, solution


# =====================================================
# GAME VARIABLES
# =====================================================

board = None
solution = None
original = None

notes = {}
selected = None
selected_number = 1

mistakes = 0
hints = 3
pencil = False

undo_stack = []

start_time = 0
paused_time = 0
pause_started = 0
final_time = 0


# =====================================================
# TEXT AND DRAW HELPERS
# =====================================================

def draw_text(text, font, color, x, y, center=True):

    image = font.render(str(text), True, color)

    if center:
        rect = image.get_rect(center=(x, y))
    else:
        rect = image.get_rect(topleft=(x, y))

    screen.blit(image, rect)


def rounded_panel(rect, color=PANEL, radius=18):

    pygame.draw.rect(
        screen, color, rect,
        border_radius=radius
    )


def draw_background():

    screen.fill(BG)

    # Decorative circles
    pygame.draw.circle(screen, (18, 35, 65), (0, 0), 190)
    pygame.draw.circle(screen, (27, 20, 65), (WIDTH, HEIGHT), 230)


# =====================================================
# GAME START
# =====================================================

def start_game(level):

    global board, solution, original
    global notes, selected, mistakes
    global hints, pencil, undo_stack
    global start_time, paused_time, final_time
    global difficulty, state

    difficulty = level

    board, solution = generate_puzzle(level)
    original = copy.deepcopy(board)

    notes = {}
    selected = None

    mistakes = 0
    hints = 3
    pencil = False

    undo_stack = []

    start_time = time.time()
    paused_time = 0
    final_time = 0

    state = PLAYING


# =====================================================
# VALIDATION
# =====================================================

def get_conflicts():

    conflicts = set()

    for r in range(9):
        for c in range(9):

            value = board[r][c]

            if value == 0:
                continue

            for other in range(9):

                if other != c and board[r][other] == value:
                    conflicts.add((r, c))
                    conflicts.add((r, other))

                if other != r and board[other][c] == value:
                    conflicts.add((r, c))
                    conflicts.add((other, c))

            br = (r // 3) * 3
            bc = (c // 3) * 3

            for rr in range(br, br + 3):
                for cc in range(bc, bc + 3):

                    if (rr, cc) != (r, c):
                        if board[rr][cc] == value:
                            conflicts.add((r, c))
                            conflicts.add((rr, cc))

    return conflicts


# =====================================================
# UNDO SYSTEM
# =====================================================

def save_undo():

    undo_stack.append((
        copy.deepcopy(board),
        copy.deepcopy(notes),
        mistakes
    ))

    if len(undo_stack) > 100:
        undo_stack.pop(0)


def undo():

    global board, notes, mistakes

    if not undo_stack:
        return

    board, notes, mistakes = undo_stack.pop()


# =====================================================
# NUMBER ENTRY
# =====================================================

def enter_number(number):

    global mistakes, state

    if state != PLAYING or selected is None:
        return

    r, c = selected

    if original[r][c] != 0:
        return

    if pencil:

        save_undo()

        notes.setdefault((r, c), set())

        if number in notes[(r, c)]:
            notes[(r, c)].remove(number)
        else:
            notes[(r, c)].add(number)

        return

    save_undo()

    if number == solution[r][c]:

        board[r][c] = number
        notes.pop((r, c), None)

        # Remove notes from the same row, column and box
        for rr in range(9):
            notes.get((rr, c), set()).discard(number)

        for cc in range(9):
            notes.get((r, cc), set()).discard(number)

        for rr in range((r // 3) * 3, (r // 3) * 3 + 3):
            for cc in range((c // 3) * 3, (c // 3) * 3 + 3):
                notes.get((rr, cc), set()).discard(number)

        if board == solution:
            global final_time
            final_time = get_elapsed()
            state = WON

    else:
        mistakes += 1


# =====================================================
# TIMER
# =====================================================

def get_elapsed():

    if state == PAUSED:
        return int(pause_started - start_time - paused_time)

    return int(time.time() - start_time - paused_time)


def format_time(seconds):

    mins, secs = divmod(max(0, seconds), 60)

    return f"{mins:02}:{secs:02}"


# =====================================================
# HINT SYSTEM
# =====================================================

def give_hint():

    global hints, board, selected

    if hints <= 0 or selected is None:
        return

    r, c = selected

    if original[r][c] != 0 or board[r][c] != 0:
        return

    save_undo()

    board[r][c] = solution[r][c]
    notes.pop((r, c), None)

    hints -= 1

    if board == solution:
        global final_time, state
        final_time = get_elapsed()
        state = WON


# =====================================================
# DRAW SUDOKU BOARD
# =====================================================

def draw_board():

    conflicts = get_conflicts()

    pygame.draw.rect(
        screen, PANEL2,
        (BOARD_X - 5, BOARD_Y - 5,
         BOARD_SIZE + 10, BOARD_SIZE + 10),
        border_radius=10
    )

    # Highlight selected row, column, box and matching numbers
    if selected:

        sr, sc = selected
        selected_value = board[sr][sc]

        for r in range(9):
            for c in range(9):

                rect = pygame.Rect(
                    BOARD_X + c * CELL,
                    BOARD_Y + r * CELL,
                    CELL, CELL
                )

                if r == sr or c == sc:
                    pygame.draw.rect(screen, (25, 42, 75), rect)

                if r // 3 == sr // 3 and c // 3 == sc // 3:
                    pygame.draw.rect(screen, (30, 48, 82), rect)

                if selected_value and board[r][c] == selected_value:
                    pygame.draw.rect(screen, (40, 70, 105), rect)

        rect = pygame.Rect(
            BOARD_X + sc * CELL,
            BOARD_Y + sr * CELL,
            CELL, CELL
        )

        pygame.draw.rect(screen, SELECT, rect)

    # Draw cells
    for r in range(9):
        for c in range(9):

            x = BOARD_X + c * CELL
            y = BOARD_Y + r * CELL

            value = board[r][c]

            if (r, c) in conflicts:
                pygame.draw.rect(
                    screen, (90, 30, 50),
                    (x + 1, y + 1, CELL - 2, CELL - 2)
                )

            if value:

                color = WHITE if original[r][c] else CYAN

                if (r, c) in conflicts:
                    color = RED

                draw_text(
                    value, NUMBER, color,
                    x + CELL // 2,
                    y + CELL // 2
                )

            else:

                for number in notes.get((r, c), set()):

                    nx = x + ((number - 1) % 3) * 20 + 10
                    ny = y + ((number - 1) // 3) * 20 + 9

                    draw_text(
                        number, NOTE_FONT, PURPLE,
                        nx, ny
                    )

    # Grid
    for i in range(10):

        thickness = 4 if i % 3 == 0 else 1

        pygame.draw.line(
            screen, GRID,
            (BOARD_X + i * CELL, BOARD_Y),
            (BOARD_X + i * CELL, BOARD_Y + BOARD_SIZE),
            thickness
        )

        pygame.draw.line(
            screen, GRID,
            (BOARD_X, BOARD_Y + i * CELL),
            (BOARD_X + BOARD_SIZE, BOARD_Y + i * CELL),
            thickness
        )

    # Selected cell outline
    if selected:

        r, c = selected

        rect = pygame.Rect(
            BOARD_X + c * CELL,
            BOARD_Y + r * CELL,
            CELL, CELL
        )

        pygame.draw.rect(screen, CYAN, rect, 3)


# =====================================================
# RIGHT SIDE PANEL
# =====================================================

def draw_side_panel():

    rounded_panel(pygame.Rect(610, 145, 345, 550))

    draw_text("GAME STATUS", MED, CYAN, 780, 180)

    pygame.draw.line(
        screen, GRID,
        (640, 205), (925, 205), 2
    )

    # Timer
    draw_text("TIME", SMALL, MUTED, 680, 245)
    draw_text(
        format_time(get_elapsed()),
        BIG, WHITE, 680, 280
    )

    # Mistakes
    draw_text("MISTAKES", SMALL, MUTED, 850, 245)
    draw_text(str(mistakes), BIG, RED, 850, 280)

    # Hints
    draw_text("HINTS AVAILABLE", SMALL, MUTED, 780, 340)
    draw_text(str(hints), BIG, YELLOW, 780, 380)

    pygame.draw.line(
        screen, GRID,
        (640, 420), (925, 420), 2
    )

    draw_text("DIFFICULTY", MED, CYAN, 780, 455)

    draw_text(
        difficulty, BIG, WHITE, 780, 495
    )

    # Action buttons
    buttons = [
        Button(645, 535, 125, 45, "HINT", PURPLE),
        Button(795, 535, 125, 45, "UNDO", BLUE),
        Button(645, 595, 125, 45, "ERASE", RED),
        Button(795, 595, 125, 45, "PAUSE", GREEN),
    ]

    for button in buttons:
        button.draw()

    draw_text(
        "P = Pencil Mode",
        SMALL, MUTED, 780, 665
    )

    return buttons


# =====================================================
# NUMBER PAD
# =====================================================

def draw_number_pad():

    for n in range(1, 10):

        x = BOARD_X + (n - 1) * 60
        y = 720

        rect = pygame.Rect(x, y, 52, 50)

        color = BLUE if n == selected_number else PANEL2

        pygame.draw.rect(
            screen, color, rect,
            border_radius=10
        )

        pygame.draw.rect(
            screen, CYAN if n == selected_number else GRID,
            rect, 2, border_radius=10
        )

        draw_text(
            n, MED, WHITE,
            rect.centerx, rect.centery
        )


# =====================================================
# PLAYING SCREEN
# =====================================================

def draw_playing():

    draw_background()

    draw_text(
        "ULTIMATE SUDOKU",
        TITLE, CYAN, 500, 48
    )

    draw_text(
        "THE ULTIMATE BRAIN CHALLENGE",
        SMALL, MUTED, 500, 95
    )

    draw_board()
    draw_side_panel()
    draw_number_pad()

    draw_text(
        "CLICK CELL  •  SELECT NUMBER  •  SOLVE THE GRID",
        SMALL, MUTED, 500, 795
    )


# =====================================================
# MAIN MENU
# =====================================================

def draw_menu():

    draw_background()

    draw_text(
        "ULTIMATE",
        TITLE, CYAN, 500, 155
    )

    draw_text(
        "SUDOKU PRO",
        TITLE, PURPLE, 500, 210
    )

    draw_text(
        "CHALLENGE YOUR BRAIN",
        MED, WHITE, 500, 280
    )

    draw_text(
        "SELECT DIFFICULTY",
        MED, MUTED, 500, 370
    )

    buttons = [
        Button(350, 420, 300, 55, "EASY", GREEN),
        Button(350, 490, 300, 55, "MEDIUM", BLUE),
        Button(350, 560, 300, 55, "HARD", PURPLE),
        Button(350, 630, 300, 55, "EXPERT", RED),
    ]

    for button in buttons:
        button.draw()

    draw_text(
        "VERSION 2.0  |  PYTHON + PYGAME",
        SMALL, MUTED, 500, 745
    )

    return buttons


# =====================================================
# PAUSE SCREEN
# =====================================================

def draw_pause():

    draw_playing()

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((5, 8, 20, 215))
    screen.blit(overlay, (0, 0))

    draw_text(
        "GAME PAUSED",
        TITLE, CYAN, 500, 340
    )

    draw_text(
        "Press SPACE to resume",
        MED, WHITE, 500, 410
    )

    draw_text(
        "Press ESC for main menu",
        SMALL, MUTED, 500, 460
    )


# =====================================================
# VICTORY SCREEN
# =====================================================

def draw_won():

    draw_background()

    draw_text(
        "PUZZLE COMPLETED!",
        TITLE, GREEN, 500, 260
    )

    draw_text(
        "EXCELLENT PERFORMANCE",
        BIG, CYAN, 500, 340
    )

    draw_text(
        "YOUR TIME: " + format_time(final_time),
        MED, WHITE, 500, 420
    )

    draw_text(
        "MISTAKES: " + str(mistakes),
        MED, WHITE, 500, 465
    )

    draw_text(
        "Press R to play again",
        MED, PURPLE, 500, 560
    )

    draw_text(
        "Press ESC for main menu",
        SMALL, MUTED, 500, 615
    )


# =====================================================
# BUTTONS AND EVENTS
# =====================================================

running = True

while running:

    clock.tick(FPS)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            mx, my = event.pos

            # MENU
            if state == MENU:

                levels = ["EASY", "MEDIUM", "HARD", "EXPERT"]

                for i, level in enumerate(levels):

                    rect = pygame.Rect(350, 420 + i * 70, 300, 55)

                    if rect.collidepoint(mx, my):
                        start_game(level)

            # PLAYING
            elif state == PLAYING:

                # Board selection
                if (BOARD_X <= mx < BOARD_X + BOARD_SIZE and
                    BOARD_Y <= my < BOARD_Y + BOARD_SIZE):

                    c = (mx - BOARD_X) // CELL
                    r = (my - BOARD_Y) // CELL

                    selected = (r, c)

                # Number pad
                for n in range(1, 10):

                    rect = pygame.Rect(
                        BOARD_X + (n - 1) * 60,
                        720, 52, 50
                    )

                    if rect.collidepoint(mx, my):
                        selected_number = n
                        enter_number(n)

                # Side panel buttons
                if pygame.Rect(645, 535, 125, 45).collidepoint(mx, my):
                    give_hint()

                elif pygame.Rect(795, 535, 125, 45).collidepoint(mx, my):
                    undo()

                elif pygame.Rect(645, 595, 125, 45).collidepoint(mx, my):
                    if selected:
                        r, c = selected

                        if original[r][c] == 0:
                            save_undo()
                            board[r][c] = 0
                            notes.pop((r, c), None)

                elif pygame.Rect(795, 595, 125, 45).collidepoint(mx, my):

                    pause_started = time.time()
                    state = PAUSED

            # PAUSED
            elif state == PAUSED:

                pass

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                if state == PLAYING:
                    pause_started = time.time()
                    state = PAUSED

                elif state == PAUSED:
                    state = MENU

                elif state == WON:
                    state = MENU

            elif state == PAUSED:

                if event.key == pygame.K_SPACE:

                    paused_time += time.time() - pause_started
                    state = PLAYING

            elif state == WON:

                if event.key == pygame.K_r:
                    start_game(difficulty)

            elif state == PLAYING:

                if event.key == pygame.K_p:
                    pencil = not pencil

                elif event.key == pygame.K_SPACE:
                    pause_started = time.time()
                    state = PAUSED

                elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):

                    if selected:
                        r, c = selected

                        if original[r][c] == 0:
                            save_undo()
                            board[r][c] = 0
                            notes.pop((r, c), None)

                elif event.key == pygame.K_z and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                    undo()

                elif pygame.K_1 <= event.key <= pygame.K_9:

                    selected_number = event.key - pygame.K_0
                    enter_number(selected_number)

                elif event.key in (
                    pygame.K_UP, pygame.K_DOWN,
                    pygame.K_LEFT, pygame.K_RIGHT
                ):

                    if selected is None:
                        selected = (0, 0)

                    else:
                        r, c = selected

                        if event.key == pygame.K_UP:
                            r = max(0, r - 1)

                        elif event.key == pygame.K_DOWN:
                            r = min(8, r + 1)

                        elif event.key == pygame.K_LEFT:
                            c = max(0, c - 1)

                        elif event.key == pygame.K_RIGHT:
                            c = min(8, c + 1)

                        selected = (r, c)

                elif event.key == pygame.K_RETURN:
                    enter_number(selected_number)

    # =================================================
    # RENDER
    # =================================================

    if state == MENU:
        draw_menu()

    elif state == PLAYING:
        draw_playing()

    elif state == PAUSED:
        draw_pause()

    elif state == WON:
        draw_won()

    pygame.display.flip()


pygame.quit()
sys.exit()
