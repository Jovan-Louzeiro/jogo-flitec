
import pygame
import random
import sys
import cv2
import os
import json
import math

from vision.camera import Camera
from vision.calibration import PerspectiveCalibration
from vision.pose import PoseDetector
from game.ranking import save_score

# ==============================
# CONFIGURAÇÕES
# ==============================

pygame.init()

HEIGHT = 320
SCALE = 2

display_info = pygame.display.Info()
desktop_width = display_info.current_w or HEIGHT
desktop_height = display_info.current_h or HEIGHT
WIDE_WIDTH = round(HEIGHT * desktop_width / desktop_height)
SQUARE_WIDTH = HEIGHT
square_shape = False
WIDTH = WIDE_WIDTH


def create_display(fullscreen):
    if fullscreen:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))

    scale = min(screen.get_width() / WIDTH, screen.get_height() / HEIGHT)
    game_display = pygame.Surface((round(WIDTH * scale), round(HEIGHT * scale)))
    font = pygame.font.Font(None, max(1, round(18 * scale)))
    big_font = pygame.font.Font(None, max(1, round(40 * scale)))
    return screen, game_display, font, big_font


fullscreen = True
screen, game_display, font, big_font = create_display(fullscreen)

pygame.display.set_caption(
    "Space Floor Invaders - F11: tela cheia / F10: quadrado/retangular"
)

canvas = pygame.Surface((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# ==============================
# CARREGAR IMAGENS
# ==============================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RANKING_PATH = os.path.join(BASE_DIR, "ranking.json")
CAMERA_AREA_PATH = os.path.join(BASE_DIR, "camera_area.json")
MAX_NAME_LENGTH = 16

PLAYER_IMAGE = pygame.image.load(
    os.path.join(BASE_DIR, "assets", "player.png")
).convert_alpha()


# ==============================
# WEBCAM E RASTREAMENTO
# ==============================

camera = Camera(camera_index=1)
detector = PoseDetector()
camera_calibration = PerspectiveCalibration()

smooth_x = 0.5
SMOOTHING = 0.18


# ==============================
# CORES
# ==============================

BLACK = (8, 10, 24)
WHITE = (255, 255, 255)
CYAN = (50, 220, 255)
GREEN = (100, 255, 100)
RED = (255, 70, 90)
YELLOW = (255, 220, 70)

STAR_LAYERS = (
    (10, 1, (55, 65, 100)),
    (20, 1, (100, 120, 160)),
    (35, 2, (165, 190, 220)),
)
star_random = random.Random()
stars = []
for _ in range(45):
    speed, size, color = star_random.choice(STAR_LAYERS)
    stars.append({
        "x": star_random.randrange(WIDTH),
        "y": star_random.uniform(0, HEIGHT),
        "speed": speed,
        "size": size,
        "color": color,
    })


def draw_space_background(surface, dt):
    surface.fill(BLACK)
    for star in stars:
        star["y"] = (star["y"] + star["speed"] * dt) % HEIGHT
        pygame.draw.rect(
            surface,
            star["color"],
            (star["x"], int(star["y"]), star["size"], star["size"]),
        )


# ==============================
# JOGADOR
# ==============================

PLAYER_WIDTH = 72
PLAYER_HEIGHT = 60

player = pygame.Rect(
    WIDTH // 2 - PLAYER_WIDTH // 2,
    HEIGHT - PLAYER_HEIGHT - 10,
    PLAYER_WIDTH,
    PLAYER_HEIGHT
)

player_speed = 180


# ==============================
# OBJETOS DO JOGO
# ==============================

bullets = []
enemies = []

score = 0
lives = 3
round_number = 1

POINTS_PER_ENEMY = 10
ENEMIES_PER_ROUND = 5

shoot_cooldown = 0
SHOOT_INTERVAL = 0.5

enemy_spawn_timer = 0

game_over = False
in_menu = True
calibrating = False
player_name = ""
ranking_saved = False
ranking = []
ranking_error = ""
camera_area = None
saved_camera_area = None
calibration_points = []
calibration_error = ""
calibration_preview_rect = None


def start_button_rect():
    scale = game_display.get_width() / WIDTH
    return pygame.Rect((WIDTH / 2 - 80) * scale, 165 * scale, 160 * scale, 38 * scale)


def validate_camera_area(points):
    if not isinstance(points, list) or len(points) != 4:
        raise ValueError("A area precisa ter exatamente quatro pontos.")

    validated_points = []
    for point in points:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError("Cada ponto precisa ter coordenadas X e Y.")
        x, y = point
        if (
            not isinstance(x, (int, float))
            or not isinstance(y, (int, float))
            or not math.isfinite(x)
            or not math.isfinite(y)
            or not 0 <= x <= 1
            or not 0 <= y <= 1
        ):
            raise ValueError("As coordenadas precisam estar entre 0 e 1.")
        validated_points.append((float(x), float(y)))

    turns = []
    for index in range(4):
        first = validated_points[index]
        second = validated_points[(index + 1) % 4]
        third = validated_points[(index + 2) % 4]
        cross = (
            (second[0] - first[0]) * (third[1] - second[1])
            - (second[1] - first[1]) * (third[0] - second[0])
        )
        if abs(cross) < 1e-6:
            raise ValueError("Os quatro pontos precisam formar uma area.")
        turns.append(cross > 0)

    if not all(turn == turns[0] for turn in turns):
        raise ValueError("Clique nos cantos da area em ordem, sem cruzar as linhas.")

    return validated_points


def load_saved_camera_area():
    try:
        with open(CAMERA_AREA_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
        return validate_camera_area(data["points"]), ""
    except FileNotFoundError:
        return None, ""
    except (OSError, ValueError, KeyError, TypeError) as error:
        return None, f"Configuracao salva indisponivel: {error}"


def camera_preview_rect(frame):
    if frame is None:
        image_width, image_height = 16, 9
    else:
        image_height, image_width = frame.shape[:2]

    available_width = max(1, screen.get_width() - 80)
    available_height = max(1, screen.get_height() - 300)
    scale = min(
        available_width / image_width,
        available_height / image_height,
    )
    preview_width = round(image_width * scale)
    preview_height = round(image_height * scale)
    top = 160 + max(0, (available_height - preview_height) // 2)
    return pygame.Rect(
        (screen.get_width() - preview_width) // 2,
        top,
        preview_width,
        preview_height,
    )


def draw_camera_calibration(frame):
    global calibration_preview_rect

    screen.fill(BLACK)
    calibration_preview_rect = camera_preview_rect(frame)

    if frame is not None:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        camera_image = pygame.image.fromstring(
            rgb_frame.tobytes(),
            (rgb_frame.shape[1], rgb_frame.shape[0]),
            "RGB",
        )
        screen.blit(
            pygame.transform.smoothscale(
                camera_image,
                calibration_preview_rect.size,
            ),
            calibration_preview_rect,
        )
        pygame.draw.rect(screen, CYAN, calibration_preview_rect, 2)
    else:
        waiting_text = font.render("Aguardando imagem da camera...", True, WHITE)
        screen.blit(
            waiting_text,
            waiting_text.get_rect(center=calibration_preview_rect.center),
        )

    screen_points = [
        (
            calibration_preview_rect.x + round(x * calibration_preview_rect.width),
            calibration_preview_rect.y + round(y * calibration_preview_rect.height),
        )
        for x, y in calibration_points
    ]
    if len(screen_points) >= 2:
        pygame.draw.lines(screen, GREEN, len(screen_points) == 4, screen_points, 3)
    for index, point in enumerate(screen_points, 1):
        pygame.draw.circle(screen, YELLOW, point, 9)
        marker = font.render(str(index), True, BLACK)
        screen.blit(marker, marker.get_rect(center=point))

    heading = font.render("CALIBRACAO DA CAMERA", True, CYAN)
    screen.blit(heading, heading.get_rect(center=(screen.get_width() // 2, 36)))

    instructions = (
        "Clique nos cantos nesta ordem: 1 sup. esquerdo -> 2 sup. direito",
        "3 inf. direito -> 4 inf. esquerdo",
    )
    for index, text in enumerate(instructions):
        rendered = font.render(text, True, WHITE)
        screen.blit(
            rendered,
            rendered.get_rect(center=(screen.get_width() // 2, 80 + index * 34)),
        )

    if len(calibration_points) == 4:
        action_text = "ENTER: salvar e jogar"
    else:
        action_text = "ENTER/S: jogar sem calibrar"
    saved_text = "P: usar area salva" if saved_camera_area else "Nenhuma area salva"
    footer_lines = (
        f"{len(calibration_points)}/4 pontos | {action_text} | {saved_text}",
        "R: limpar pontos | ESC: sair",
    )
    for index, text in enumerate(footer_lines):
        rendered_footer = font.render(text, True, WHITE)
        screen.blit(
            rendered_footer,
            rendered_footer.get_rect(
                center=(
                    screen.get_width() // 2,
                    screen.get_height() - 72 + index * 36,
                )
            ),
        )

    if calibration_error:
        error_text = font.render(calibration_error, True, RED)
        screen.blit(
            error_text,
            error_text.get_rect(
                center=(screen.get_width() // 2, screen.get_height() - 112)
            ),
        )


def begin_camera_calibration():
    global calibrating, in_menu
    global saved_camera_area, calibration_error

    calibration_points.clear()
    saved_camera_area, calibration_error = load_saved_camera_area()
    calibrating = True
    in_menu = False


# ==============================
# DESENHAR NAVE
# ==============================

HIT_DURATION = 0.6
hit_timer = 0


def draw_player(surface, player):

    image = pygame.transform.scale(
        PLAYER_IMAGE,
        (player.width, player.height)
    )

    if hit_timer > 0:
        # Pisca em vermelho, diminuindo a intensidade ao longo da animação
        pulse = 0.5 + 0.5 * math.cos(hit_timer * 30)
        intensity = round(255 * (hit_timer / HIT_DURATION) * pulse)
        image.fill((intensity, 0, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        image.fill((255, 255 - intensity, 255 - intensity, 255), special_flags=pygame.BLEND_RGBA_MIN)

    surface.blit(image, player)


# ==============================
# DESENHAR ALIENÍGENA
# ==============================

ENEMY_WIDTH = 36
ENEMY_HEIGHT = 27


def draw_enemy(surface, rect):

    sprite = pygame.Surface((24, 18), pygame.SRCALPHA)

    pygame.draw.rect(sprite, GREEN, (5, 0, 14, 5))
    pygame.draw.rect(sprite, GREEN, (2, 5, 20, 8))
    pygame.draw.rect(sprite, BLACK, (6, 7, 4, 4))
    pygame.draw.rect(sprite, BLACK, (14, 7, 4, 4))
    pygame.draw.rect(sprite, GREEN, (0, 13, 5, 4))
    pygame.draw.rect(sprite, GREEN, (19, 13, 5, 4))

    surface.blit(pygame.transform.scale(sprite, rect.size), rect)


# ==============================
# CRIAR ALIENÍGENA
# ==============================

def spawn_enemy():

    x = random.randint(10, WIDTH - ENEMY_WIDTH - 10)

    rect = pygame.Rect(x, -ENEMY_HEIGHT, ENEMY_WIDTH, ENEMY_HEIGHT)

    enemies.append({
        "rect": rect,
        "y": float(-ENEMY_HEIGHT),
        "speed": random.randint(45, 75)
    })


# ==============================
# REINICIAR JOGO
# ==============================

def restart_game():

    global score, lives, round_number
    global game_over
    global enemy_spawn_timer
    global shoot_cooldown, hit_timer
    global smooth_x
    global player_name, ranking_saved, ranking_error

    player.centerx = WIDTH // 2

    bullets.clear()
    enemies.clear()

    score = 0
    lives = 3
    round_number = 1

    enemy_spawn_timer = 0
    shoot_cooldown = 0
    hit_timer = 0

    smooth_x = 0.5
    player_name = ""
    ranking_saved = False
    ranking_error = ""
    pygame.key.stop_text_input()


# ==============================
# DETECTAR POSIÇÃO DO JOGADOR
# ==============================

def detect_body_position():

    frame = camera.read()

    if frame is None:
        return None

    frame = cv2.flip(frame, 1)

    data = detector.process(frame)

    if data:
        position_x = data["position_x"]
        position_y = data["position_y"]

        if camera_area is None:
            return max(0.0, min(1.0, position_x))
        mapped_x, mapped_y = camera_calibration.transform_point(
            position_x,
            position_y,
        )
        if not camera_calibration.is_inside(mapped_x, mapped_y):
            return None

        return max(0.0, min(1.0, mapped_x))

    return None


# ==============================
# ENCERRAR RECURSOS
# ==============================

def close_devices():

    detector.close()
    camera.release()
    cv2.destroyAllWindows()


# ==============================
# LOOP PRINCIPAL
# ==============================

try:

    running = True

    while running:

        dt = min(clock.tick(60) / 1000, 0.05)

        # ==============================
        # EVENTOS
        # ==============================

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                if event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    screen, game_display, font, big_font = create_display(fullscreen)

                if event.key == pygame.K_F10:
                    old_width = WIDTH
                    square_shape = not square_shape
                    WIDTH = SQUARE_WIDTH if square_shape else WIDE_WIDTH
                    canvas = pygame.Surface((WIDTH, HEIGHT))
                    for star in stars:
                        star["x"] = min(WIDTH - 1, int(star["x"] * WIDTH / old_width))
                    player.centerx = round(player.centerx * WIDTH / old_width)
                    player.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))
                    for enemy in enemies:
                        enemy["rect"].x = min(enemy["rect"].x, WIDTH - enemy["rect"].width)
                    screen, game_display, font, big_font = create_display(fullscreen)

                if in_menu and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    begin_camera_calibration()
                elif calibrating:
                    if event.key == pygame.K_r:
                        calibration_points.clear()
                        calibration_error = ""
                    elif event.key == pygame.K_s:
                        camera_area = None
                        calibrating = False
                    elif event.key == pygame.K_p:
                        if saved_camera_area is None:
                            calibration_error = "Nao existe uma area salva para reutilizar."
                        else:
                            camera_area = saved_camera_area
                            camera_calibration.set_points(camera_area)
                            calibration_error = ""
                            calibrating = False
                    elif event.key == pygame.K_RETURN:
                        if len(calibration_points) == 4:
                            try:
                                camera_area = validate_camera_area(calibration_points)
                                camera_calibration.set_points(camera_area)
                                with open(
                                    CAMERA_AREA_PATH,
                                    "w",
                                    encoding="utf-8",
                                ) as file:
                                    json.dump(
                                        {"points": camera_area},
                                        file,
                                        indent=2,
                                    )
                            except (OSError, ValueError, TypeError) as error:
                                calibration_error = f"Nao foi possivel salvar a area: {error}"
                            else:
                                saved_camera_area = camera_area
                                calibration_error = ""
                                calibrating = False
                        else:
                            camera_area = None
                            calibrating = False
                elif game_over:
                    if event.key == pygame.K_BACKSPACE and not ranking_saved:
                        player_name = player_name[:-1]
                    elif event.key == pygame.K_RETURN:
                        if ranking_saved:
                            restart_game()
                        elif player_name.strip():
                            try:
                                ranking = save_score(RANKING_PATH, player_name, score)
                            except (OSError, ValueError) as error:
                                ranking_error = "Erro ao salvar. Tente novamente."
                                print(f"Erro no ranking: {error}", file=sys.stderr)
                            else:
                                ranking_saved = True
                                ranking_error = ""
                                pygame.key.stop_text_input()
                        else:
                            ranking_error = "Digite seu nome."

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if in_menu:
                    offset_x = (screen.get_width() - game_display.get_width()) // 2
                    offset_y = (screen.get_height() - game_display.get_height()) // 2
                    if start_button_rect().move(offset_x, offset_y).collidepoint(event.pos):
                        begin_camera_calibration()
                elif (
                    calibrating
                    and calibration_preview_rect is not None
                    and calibration_preview_rect.collidepoint(event.pos)
                    and len(calibration_points) < 4
                ):
                    calibration_points.append([
                        (event.pos[0] - calibration_preview_rect.x)
                        / calibration_preview_rect.width,
                        (event.pos[1] - calibration_preview_rect.y)
                        / calibration_preview_rect.height,
                    ])
                    calibration_error = ""

            if event.type == pygame.TEXTINPUT and game_over and not ranking_saved:
                player_name += "".join(
                    character for character in event.text if character.isprintable()
                )[:MAX_NAME_LENGTH - len(player_name)]
                ranking_error = ""

        keys = pygame.key.get_pressed()

        draw_space_background(canvas, dt)

        if calibrating:
            camera_frame = camera.read()
            if camera_frame is not None:
                camera_frame = cv2.flip(camera_frame, 1)
            draw_camera_calibration(camera_frame)
            pygame.display.flip()
            continue

        if in_menu:
            pygame.transform.scale(canvas, game_display.get_size(), game_display)
            display_scale = game_display.get_width() / WIDTH

            for text, y in (("SPACE FLOOR", 62), ("INVADERS", 100)):
                rendered = big_font.render(text, True, CYAN)
                game_display.blit(
                    rendered,
                    rendered.get_rect(center=(WIDTH * display_scale / 2, y * display_scale))
                )

            button = start_button_rect()
            pygame.draw.rect(game_display, GREEN, button, max(1, round(2 * display_scale)))
            label = font.render("INICIAR", True, WHITE)
            game_display.blit(label, label.get_rect(center=button.center))

            for text, y in (
                ("ENTER OU ESPACO: CONFIGURAR AREA", 225),
                ("F11: TELA CHEIA    F10: QUADRADO/RETANGULAR", 255),
                ("ESC: SAIR", 275),
            ):
                rendered = font.render(text, True, WHITE)
                game_display.blit(
                    rendered,
                    rendered.get_rect(center=(WIDTH * display_scale / 2, y * display_scale))
                )

            screen.fill((0, 0, 0))
            screen.blit(game_display, game_display.get_rect(center=screen.get_rect().center))
            pygame.display.flip()
            continue

        if not game_over:

            # ==============================
            # CONTROLE CORPORAL
            # ==============================

            detected_x = detect_body_position()

            if detected_x is not None:

                smooth_x += (
                    detected_x - smooth_x
                ) * SMOOTHING

                player.centerx = int(smooth_x * WIDTH)

            else:

                # CONTROLE PELO TECLADO

                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    player.x -= int(player_speed * dt)

                if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    player.x += int(player_speed * dt)

            # Impedir saída da tela

            player.clamp_ip(
                pygame.Rect(0, 0, WIDTH, HEIGHT)
            )

            # ==============================
            # DISPARO AUTOMÁTICO
            # ==============================

            shoot_cooldown -= dt

            if shoot_cooldown <= 0:

                bullet = pygame.Rect(
                    player.centerx - 2,
                    player.top - 8,
                    4,
                    10
                )

                bullets.append(bullet)

                shoot_cooldown = SHOOT_INTERVAL

            # ==============================
            # MOVIMENTAÇÃO DOS TIROS
            # ==============================

            for bullet in bullets[:]:

                bullet.y -= int(260 * dt)

                if bullet.bottom < 0:
                    bullets.remove(bullet)

            # ==============================
            # CRIAÇÃO DOS INIMIGOS
            # ==============================

            enemy_spawn_timer += dt

            spawn_interval = 0.8 + 1.2 / (1 + 0.15 * (round_number - 1))

            if enemy_spawn_timer >= spawn_interval:

                spawn_enemy()
                enemy_spawn_timer = 0

            # ==============================
            # MOVIMENTAÇÃO DOS INIMIGOS
            # ==============================

            for enemy in enemies[:]:

                enemy["y"] += enemy["speed"] * dt
                enemy["rect"].y = round(enemy["y"])

                # Inimigo chegou ao final da tela

                if enemy["rect"].top > HEIGHT:

                    enemies.remove(enemy)
                    lives -= 1
                    hit_timer = HIT_DURATION

                    if lives <= 0:
                        game_over = True

                    continue

                # Colisão com a nave

                if enemy["rect"].colliderect(player):

                    enemies.remove(enemy)
                    lives -= 1
                    hit_timer = HIT_DURATION

                    if lives <= 0:
                        game_over = True

                    continue

                # Colisão com os disparos

                for bullet in bullets[:]:

                    if enemy["rect"].colliderect(bullet):

                        bullets.remove(bullet)
                        enemies.remove(enemy)

                        score += POINTS_PER_ENEMY
                        round_number = score // (POINTS_PER_ENEMY * ENEMIES_PER_ROUND) + 1
                        break

            if game_over:
                pygame.key.start_text_input()

        # ==============================
        # DESENHAR JOGO
        # ==============================

        # Nave

        hit_timer = max(0, hit_timer - dt)
        draw_player(canvas, player)

        # Inimigos

        for enemy in enemies:
            draw_enemy(canvas, enemy["rect"])

        # Disparos

        for bullet in bullets:

            pygame.draw.rect(
                canvas,
                YELLOW,
                bullet
            )

        pygame.transform.scale(
            canvas,
            game_display.get_size(),
            game_display
        )

        display_scale = game_display.get_width() / WIDTH

        # ==============================
        # INTERFACE
        # ==============================

        score_text = font.render(
            f"SCORE: {score}",
            True,
            WHITE
        )

        lives_text = font.render(
            f"VIDAS: {lives}",
            True,
            WHITE
        )

        round_text = font.render(
            f"RODADA: {round_number}",
            True,
            WHITE
        )

        game_display.blit(score_text, (10 * display_scale, 10 * display_scale))
        game_display.blit(
            round_text,
            round_text.get_rect(center=(WIDTH * display_scale / 2, 17 * display_scale))
        )
        game_display.blit(
            lives_text,
            lives_text.get_rect(topright=((WIDTH - 10) * display_scale, 10 * display_scale))
        )

        # ==============================
        # GAME OVER
        # ==============================

        if game_over:

            overlay = pygame.Surface(
                game_display.get_size(),
                pygame.SRCALPHA
            )

            overlay.fill((0, 0, 0, 180))
            game_display.blit(overlay, (0, 0))

            title = big_font.render(
                "RANKING" if ranking_saved else "GAME OVER",
                True,
                RED
            )

            game_display.blit(
                title,
                title.get_rect(
                    center=(WIDTH * display_scale / 2, 40 * display_scale)
                )
            )

            if ranking_saved:
                lines = [
                    f"{index}. {entry['name']} - {entry['score']}"
                    for index, entry in enumerate(ranking, 1)
                ]
                lines.append("ENTER PARA REINICIAR")
                positions = [85 + index * 30 for index in range(len(ranking))] + [275]
            else:
                lines = [
                    f"PONTOS: {score}",
                    "DIGITE SEU NOME:",
                    f"{player_name}_",
                    ranking_error or "ENTER PARA SALVAR",
                ]
                positions = [90, 130, 160, 205]

            for text, y in zip(lines, positions):
                rendered = font.render(text, True, RED if text == ranking_error else WHITE)
                game_display.blit(
                    rendered,
                    rendered.get_rect(center=(WIDTH * display_scale / 2, y * display_scale))
                )

            fullscreen_hint = font.render("F11: TELA CHEIA   F10: FORMATO", True, WHITE)
            game_display.blit(
                fullscreen_hint,
                fullscreen_hint.get_rect(center=(WIDTH * display_scale / 2, 305 * display_scale))
            )

        screen.fill((0, 0, 0))
        screen.blit(game_display, game_display.get_rect(center=screen.get_rect().center))

        # ==============================
        # EXIBIR TELA
        # ==============================

        pygame.display.flip()

finally:

    close_devices()
    pygame.quit()
    sys.exit()
