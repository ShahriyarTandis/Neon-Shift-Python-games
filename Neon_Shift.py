import math
import random

import pygame


pygame.init()

WIDTH, HEIGHT = 960, 700
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NEON SHIFT | Circuit Runner")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 24, bold=True)
SMALL_FONT = pygame.font.SysFont("consolas", 16, bold=True)
BIG_FONT = pygame.font.SysFont("consolas", 72, bold=True)

BLACK = (6, 7, 17)
PANEL = (10, 15, 31)
WHITE = (237, 250, 255)
CYAN = (44, 239, 255)
PINK = (255, 58, 170)
VIOLET = (154, 89, 255)
YELLOW = (255, 226, 92)
RED = (255, 71, 106)
MUTED = (101, 130, 157)

WORLD = pygame.Rect(70, 116, 820, 520)
PLAY_BUTTON = pygame.Rect(WIDTH // 2 - 118, 425, 236, 58)
RETRY_BUTTON = pygame.Rect(WIDTH // 2 - 118, 432, 236, 58)

MENU = 0
PLAYING = 1
PAUSED = 2
GAME_OVER = 3


def draw_text(text, font, color, x, y, center=True):
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    if center:
        rect.center = (int(x), int(y))
    else:
        rect.topleft = (int(x), int(y))
    screen.blit(image, rect)


def draw_button(text, rect, mouse):
    hover = rect.collidepoint(mouse)
    fill = (15, 52, 67) if hover else (11, 25, 43)
    border = CYAN if hover else (38, 148, 172)
    pygame.draw.rect(screen, fill, rect, border_radius=8)
    pygame.draw.rect(screen, border, rect, 2, border_radius=8)
    draw_text(text, FONT, WHITE, rect.centerx, rect.centery)


def draw_background(scene_time):
    screen.fill(BLACK)
    pygame.draw.rect(screen, PANEL, WORLD)

    grid = 42
    offset = int(scene_time * 30) % grid
    for x in range(0, WIDTH + grid, grid):
        pygame.draw.line(screen, (13, 27, 45), (x, 0), (x, HEIGHT), 1)
    for y in range(-grid, HEIGHT + grid, grid):
        row_y = y + offset
        pygame.draw.line(screen, (13, 27, 45), (0, row_y), (WIDTH, row_y), 1)

    for x in range(WORLD.left + 30, WORLD.right, 52):
        pygame.draw.line(screen, (15, 36, 54), (x, WORLD.top), (x, WORLD.bottom), 1)
    for y in range(WORLD.top + 26, WORLD.bottom, 52):
        pygame.draw.line(screen, (15, 36, 54), (WORLD.left, y), (WORLD.right, y), 1)

    pygame.draw.rect(screen, (22, 95, 116), WORLD, 1, border_radius=8)
    corner = 20
    for x, direction_x in ((WORLD.left, 1), (WORLD.right, -1)):
        for y, direction_y in ((WORLD.top, 1), (WORLD.bottom, -1)):
            pygame.draw.line(
                screen,
                CYAN,
                (x, y + direction_y * corner),
                (x, y),
                2,
            )
            pygame.draw.line(
                screen,
                CYAN,
                (x, y),
                (x + direction_x * corner, y),
                2,
            )


def make_orb():
    return {
        "pos": pygame.Vector2(
            random.randint(WORLD.left + 42, WORLD.right - 42),
            random.randint(WORLD.top + 42, WORLD.bottom - 42),
        ),
        "phase": random.uniform(0, math.tau),
    }


def make_hazard(level):
    side = random.randrange(4)
    if side == 0:
        pos = pygame.Vector2(random.randint(WORLD.left, WORLD.right), WORLD.top - 24)
    elif side == 1:
        pos = pygame.Vector2(random.randint(WORLD.left, WORLD.right), WORLD.bottom + 24)
    elif side == 2:
        pos = pygame.Vector2(WORLD.left - 24, random.randint(WORLD.top, WORLD.bottom))
    else:
        pos = pygame.Vector2(WORLD.right + 24, random.randint(WORLD.top, WORLD.bottom))

    target = pygame.Vector2(
        random.randint(WORLD.left + 70, WORLD.right - 70),
        random.randint(WORLD.top + 70, WORLD.bottom - 70),
    )
    direction = target - pos
    if direction.length_squared() == 0:
        direction = pygame.Vector2(1, 0)
    direction = direction.normalize().rotate(random.uniform(-24, 24))

    return {
        "pos": pos,
        "vel": direction * (100 + min(level, 12) * 8 + random.randint(0, 35)),
        "radius": random.randint(15, 20),
        "angle": random.uniform(0, math.tau),
        "spin": random.choice((-1, 1)) * random.uniform(1.0, 2.6),
    }


def create_game():
    return {
        "player": {
            "pos": pygame.Vector2(WORLD.centerx, WORLD.bottom - 76),
            "vel": pygame.Vector2(),
            "direction": pygame.Vector2(0, -1),
            "dash_direction": pygame.Vector2(0, -1),
            "dash_left": 0.0,
            "dash_cooldown": 0.0,
            "invulnerable": 0.0,
        },
        "hazards": [],
        "particles": [],
        "orb": make_orb(),
        "spawn_timer": 0.65,
        "score": 0,
        "level": 1,
        "lives": 3,
        "combo": 0,
        "combo_timer": 0.0,
        "flash": 0.0,
    }


def burst(game, position, color, count=18):
    for _ in range(count):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(45, 230)
        game["particles"].append(
            {
                "pos": pygame.Vector2(position),
                "vel": pygame.Vector2(math.cos(angle), math.sin(angle)) * speed,
                "life": random.uniform(0.25, 0.75),
                "max_life": 0.75,
                "size": random.randint(2, 4),
                "color": color,
            }
        )


def start_dash(game):
    player = game["player"]
    if player["dash_cooldown"] > 0:
        return
    player["dash_direction"] = pygame.Vector2(player["direction"])
    player["dash_left"] = 0.18
    player["dash_cooldown"] = 1.1
    player["invulnerable"] = max(player["invulnerable"], 0.24)
    burst(game, player["pos"] - player["dash_direction"] * 10, CYAN, 8)


def update_game(game, dt, keys):
    player = game["player"]
    pos = player["pos"]
    game["flash"] = max(0, game["flash"] - dt)
    player["invulnerable"] = max(0, player["invulnerable"] - dt)
    player["dash_cooldown"] = max(0, player["dash_cooldown"] - dt)
    player["dash_left"] = max(0, player["dash_left"] - dt)

    move = pygame.Vector2(
        int(keys[pygame.K_RIGHT] or keys[pygame.K_d])
        - int(keys[pygame.K_LEFT] or keys[pygame.K_a]),
        int(keys[pygame.K_DOWN] or keys[pygame.K_s])
        - int(keys[pygame.K_UP] or keys[pygame.K_w]),
    )
    if move.length_squared() > 0:
        move = move.normalize()
        player["direction"] = pygame.Vector2(move)

    dashing = player["dash_left"] > 0
    direction = player["dash_direction"] if dashing else move
    speed = 680 if dashing else 285
    target_velocity = direction * speed
    player["vel"] += (target_velocity - player["vel"]) * min(1, dt * (14 if dashing else 10))
    pos += player["vel"] * dt
    pos.x = max(WORLD.left + 20, min(WORLD.right - 20, pos.x))
    pos.y = max(WORLD.top + 20, min(WORLD.bottom - 20, pos.y))

    game["level"] = 1 + game["score"] // 250
    game["spawn_timer"] -= dt
    if game["spawn_timer"] <= 0:
        game["hazards"].append(make_hazard(game["level"]))
        delay = max(0.42, 1.12 - (game["level"] - 1) * 0.045)
        game["spawn_timer"] = delay + random.uniform(-0.12, 0.12)

    orb = game["orb"]
    orb["phase"] += dt * 4
    if pos.distance_to(orb["pos"]) < 28:
        game["combo"] = min(game["combo"] + 1, 8)
        game["combo_timer"] = 2.0
        game["score"] += 25 * game["combo"]
        burst(game, orb["pos"], YELLOW, 22)
        game["orb"] = make_orb()

    if game["combo_timer"] > 0:
        game["combo_timer"] -= dt
        if game["combo_timer"] <= 0:
            game["combo"] = 0

    for hazard in game["hazards"][:]:
        hazard["pos"] += hazard["vel"] * dt
        hazard["angle"] += hazard["spin"] * dt
        if (
            hazard["pos"].x < WORLD.left - 60
            or hazard["pos"].x > WORLD.right + 60
            or hazard["pos"].y < WORLD.top - 60
            or hazard["pos"].y > WORLD.bottom + 60
        ):
            game["hazards"].remove(hazard)
            continue

        if (
            player["invulnerable"] <= 0
            and pos.distance_to(hazard["pos"]) < hazard["radius"] + 14
        ):
            game["lives"] -= 1
            game["combo"] = 0
            game["combo_timer"] = 0
            game["flash"] = 0.22
            player["invulnerable"] = 1.15
            knockback = pos - hazard["pos"]
            if knockback.length_squared() == 0:
                knockback = pygame.Vector2(0, -1)
            pos += knockback.normalize() * 24
            burst(game, hazard["pos"], PINK, 24)
            game["hazards"].remove(hazard)

    for particle in game["particles"][:]:
        particle["pos"] += particle["vel"] * dt
        particle["vel"] *= max(0, 1 - dt * 3.6)
        particle["life"] -= dt
        if particle["life"] <= 0:
            game["particles"].remove(particle)


def draw_orb(game, glow_layer, scene_time):
    orb = game["orb"]
    x, y = int(orb["pos"].x), int(orb["pos"].y + math.sin(orb["phase"]) * 3)
    radius = 10 + int((math.sin(orb["phase"] * 1.7) + 1) * 2)
    pygame.draw.circle(glow_layer, (*YELLOW, 34), (x, y), radius * 4)
    pygame.draw.circle(glow_layer, (*YELLOW, 50), (x, y), radius * 2)
    points = []
    for index in range(4):
        angle = scene_time * 1.4 + index * math.pi / 2
        points.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
    pygame.draw.polygon(screen, YELLOW, points, 2)
    pygame.draw.circle(screen, WHITE, (x, y), 3)


def draw_hazard(hazard, glow_layer):
    pos = hazard["pos"]
    radius = hazard["radius"]
    center = (int(pos.x), int(pos.y))
    pygame.draw.circle(glow_layer, (*PINK, 22), center, radius * 3)
    points = []
    for index in range(8):
        angle = hazard["angle"] + index * math.tau / 8
        points.append(
            (
                int(pos.x + math.cos(angle) * radius),
                int(pos.y + math.sin(angle) * radius),
            )
        )
    pygame.draw.polygon(screen, (37, 16, 42), points)
    pygame.draw.polygon(screen, PINK, points, 2)
    pygame.draw.circle(screen, RED, center, 4)


def draw_player(player, glow_layer, scene_time):
    if player["invulnerable"] > 0 and int(scene_time * 18) % 2 == 0:
        return

    pos = player["pos"]
    direction = player["direction"]
    side = pygame.Vector2(-direction.y, direction.x)
    points = [
        pos + direction * 20,
        pos - direction * 13 + side * 11,
        pos - direction * 7,
        pos - direction * 13 - side * 11,
    ]
    points = [(int(point.x), int(point.y)) for point in points]
    center = (int(pos.x), int(pos.y))
    pygame.draw.circle(glow_layer, (*CYAN, 30), center, 45)
    pygame.draw.polygon(glow_layer, (*CYAN, 38), points)
    pygame.draw.polygon(screen, (9, 37, 53), points)
    pygame.draw.polygon(screen, CYAN, points, 2)
    pygame.draw.circle(screen, WHITE, center, 3)


def draw_particles(game, glow_layer):
    for particle in game["particles"]:
        pos = particle["pos"]
        alpha = max(0, min(255, int(255 * particle["life"] / particle["max_life"])))
        radius = max(1, int(particle["size"] * particle["life"] / particle["max_life"]))
        pygame.draw.circle(glow_layer, (*particle["color"], alpha // 5), (int(pos.x), int(pos.y)), radius * 4)
        pygame.draw.circle(screen, particle["color"], (int(pos.x), int(pos.y)), radius)


def draw_hud(game, best_score):
    draw_text("SCORE", SMALL_FONT, MUTED, WORLD.left + 4, 33, False)
    draw_text(f"{game['score']:06}", FONT, WHITE, WORLD.left + 4, 54, False)

    draw_text(f"LEVEL {game['level']}", SMALL_FONT, CYAN, WIDTH // 2, 42)
    if game["combo"] > 1:
        draw_text(f"CHAIN  x{game['combo']}", SMALL_FONT, YELLOW, WIDTH // 2, 68)

    draw_text("BEST", SMALL_FONT, MUTED, WORLD.right - 124, 33, False)
    draw_text(f"{best_score:06}", FONT, WHITE, WORLD.right - 124, 54, False)
    for index in range(3):
        color = PINK if index < game["lives"] else (48, 39, 61)
        pygame.draw.circle(screen, color, (WORLD.right - 110 + index * 23, 91), 6)


def draw_game(game, glow_layer, scene_time, best_score):
    draw_hud(game, best_score)
    draw_orb(game, glow_layer, scene_time)
    for hazard in game["hazards"]:
        draw_hazard(hazard, glow_layer)
    draw_particles(game, glow_layer)
    draw_player(game["player"], glow_layer, scene_time)
    player = game["player"]
    cooldown = player["dash_cooldown"]
    ready = cooldown <= 0
    dash_color = CYAN if ready else MUTED
    dash_width = 34 if ready else max(2, int(34 * (1 - cooldown / 1.1)))
    pygame.draw.rect(screen, (26, 38, 55), (WORLD.left + 3, WORLD.bottom + 14, 82, 4), border_radius=2)
    pygame.draw.rect(screen, dash_color, (WORLD.left + 3, WORLD.bottom + 14, dash_width, 4), border_radius=2)
    draw_text("SHIFT  DASH", SMALL_FONT, MUTED, WORLD.left + 96, WORLD.bottom + 8, False)


def draw_menu(mouse, best_score):
    draw_text("NEON", BIG_FONT, CYAN, WIDTH // 2, 190)
    draw_text("SHIFT", BIG_FONT, WHITE, WIDTH // 2, 264)
    pygame.draw.line(screen, PINK, (WIDTH // 2 - 116, 311), (WIDTH // 2 + 116, 311), 2)
    draw_text("CIRCUIT RUNNER  /  ARCADE 01", SMALL_FONT, MUTED, WIDTH // 2, 343)
    draw_button("START RUN", PLAY_BUTTON, mouse)
    draw_text("MOVE  WASD / ARROWS     DASH  SHIFT", SMALL_FONT, WHITE, WIDTH // 2, 526)
    draw_text("COLLECT THE SIGNAL. AVOID THE GLITCH.", SMALL_FONT, MUTED, WIDTH // 2, 555)
    if best_score:
        draw_text(f"PERSONAL BEST  {best_score:06}", SMALL_FONT, CYAN, WIDTH // 2, 597)


def draw_paused(mouse):
    veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    veil.fill((3, 5, 14, 188))
    screen.blit(veil, (0, 0))
    draw_text("PAUSED", BIG_FONT, CYAN, WIDTH // 2, 270)
    draw_text("PRESS ENTER OR ESC TO RESUME", SMALL_FONT, WHITE, WIDTH // 2, 340)
    draw_text("MOVE  WASD / ARROWS     DASH  SHIFT", SMALL_FONT, MUTED, WIDTH // 2, 378)


def draw_game_over(mouse, game, best_score):
    draw_text("RUN ENDED", BIG_FONT, PINK, WIDTH // 2, 230)
    draw_text(f"FINAL SCORE  {game['score']:06}", FONT, WHITE, WIDTH // 2, 322)
    draw_text(f"BEST  {best_score:06}     REACHED  LEVEL {game['level']}", SMALL_FONT, CYAN, WIDTH // 2, 365)
    draw_button("TRY AGAIN", RETRY_BUTTON, mouse)
    draw_text("PRESS ENTER TO RESTART", SMALL_FONT, MUTED, WIDTH // 2, 532)


def main():
    game = create_game()
    state = MENU
    best_score = 0
    scene_time = 0.0
    glow_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000, 0.035)
        scene_time += dt
        mouse = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state == PLAYING:
                        state = PAUSED
                    elif state == PAUSED:
                        state = PLAYING
                    else:
                        running = False
                elif state in (MENU, GAME_OVER) and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    game = create_game()
                    state = PLAYING
                elif state == PAUSED and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    state = PLAYING
                elif state == PLAYING and event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    start_dash(game)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == MENU and PLAY_BUTTON.collidepoint(event.pos):
                    game = create_game()
                    state = PLAYING
                elif state == GAME_OVER and RETRY_BUTTON.collidepoint(event.pos):
                    game = create_game()
                    state = PLAYING

        if state == PLAYING:
            update_game(game, dt, pygame.key.get_pressed())
            best_score = max(best_score, game["score"])
            if game["lives"] <= 0:
                state = GAME_OVER

        draw_background(scene_time)
        glow_layer.fill((0, 0, 0, 0))

        if state == MENU:
            draw_menu(mouse, best_score)
        else:
            draw_game(game, glow_layer, scene_time, best_score)
            screen.blit(glow_layer, (0, 0), special_flags=pygame.BLEND_ADD)
            if game["flash"] > 0:
                flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                alpha = int(55 * game["flash"] / 0.22)
                flash.fill((255, 35, 105, alpha))
                screen.blit(flash, (0, 0))
            if state == PAUSED:
                draw_paused(mouse)
            elif state == GAME_OVER:
                draw_game_over(mouse, game, best_score)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()