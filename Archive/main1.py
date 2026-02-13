# main.py
import pygame
import random
import sys
import math
from config import *
from models import Target, Torpedo
from graphics import *
from utils import find_target_by_id
from sound import SoundSystem

pygame.init()
screen = pygame.display.set_mode((SCREEN_SIZE, SCREEN_SIZE))
pygame.display.set_caption("ТАКТИЧЕСКИЙ СИМУЛЯТОР ПЛ • ФИНАЛЬНАЯ ВЕРСИЯ")
clock = pygame.time.Clock()
sound_system = SoundSystem()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# Инициализация
targets: list[Target] = []
torpedoes: list[Torpedo] = []
explosions = []
hits = 0
last_spawn = 0.0
last_sonar = 0.0
sonar_ready = True
selected_target = None
time_elapsed = 0.0
game_active = True
paused = False

def generate_target():
    """
    Генерирует цель на периметре (120–200 кбт), курс направлен на ПЛ ±30°.
    """
    types = ["DESTROYER", "FRIGATE", "TRANSPORT", "SUBMARINE"]
    tt = random.choice(types)
    
    # Дистанция: 120–200 кбт
    dist = random.uniform(120, 200)
    # Пеленг: случайный
    bearing = random.uniform(0, 360)
    
    # Курс: строго на ПЛ (пеленг + 180°), с разбросом ±30°
    course = (bearing + 180 + random.uniform(-30, 30)) % 360
    speed = random.uniform(12, 32)
    
    return Target(bearing=bearing, distance=dist, course=course, speed=speed, target_type=tt, id=random.randint(100, 999))
# В основном цикле:
# - Обработка событий (пуск торпеды, выбор цели)
# - Обновление целей и торпед
# - Отрисовка всего

for _ in range(3):
    targets.append(generate_target())

running = True
while running:
    dt = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_PAUSE:
                paused = not paused
            elif event.key == pygame.K_r and not paused:
                random.seed(int(pygame.time.get_ticks() / 1000))
                targets.clear(); torpedoes.clear(); explosions.clear()
                hits = 0; time_elapsed = 0.0; last_spawn = 0.0; last_sonar = 0.0
                sonar_ready = True; selected_target = None; game_active = True
                for _ in range(3):
                    targets.append(generate_target())
            elif event.key == pygame.K_SPACE and selected_target:
                try:
                    torpedo = Torpedo(bearing=0, target_id=selected_target.id, target_type=selected_target.target_type)
                    torpedo.calculate_trajectory(selected_target)
                    torpedoes.append(torpedo)
                    sound_system.play('shoot')
                except Exception as e:
                    print(f"Ошибка пуска: {e}")
            elif event.key == pygame.K_g:
                sound_system.play('sonar')
                sonar_ready = False
                last_sonar = time_elapsed
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not paused:
            mx, my = event.pos
            closest = None
            min_dist = 40
            for t in targets:
                rad = math.radians(t.bearing - 90)
                tx = CENTER[0] + t.distance * SCALE * math.cos(rad)
                ty = CENTER[1] + t.distance * SCALE * math.sin(rad)
                d = math.hypot(mx - tx, my - ty)
                if d < min_dist:
                    min_dist, closest = d, t
            selected_target = closest

    if not game_active:
        draw_chart(screen)
        for t in targets: draw_target(screen, t)
        pygame.display.flip()
        continue

    if not paused:
        if time_elapsed - last_sonar > SONAR_INTERVAL:
            sonar_ready = True
            last_sonar = time_elapsed

        time_elapsed += dt
        if time_elapsed - last_spawn > SPAWN_INTERVAL and len(targets) < 8:
            targets.append(generate_target())
            last_spawn = time_elapsed

        for t in targets[:]:
            t.update(dt)
            if t.distance > MAX_DISTANCE_KBT * 1.3:
                targets.remove(t)

        for t in torpedoes[:]:
            t.update(dt, targets)
            if t.phase == 2:
                for target in targets[:]:
                    if target.id == t.target_id:
                        rad = math.radians(target.bearing - 90)
                        tx = CENTER[0] + target.distance * SCALE * math.cos(rad)
                        ty = CENTER[1] + target.distance * SCALE * math.sin(rad)
                        if math.hypot(t.x - tx, t.y - ty) < 30:
                            hits += 1
                            explosions.append((tx, ty, pygame.time.get_ticks()))
                            targets.remove(target)
                            torpedoes.remove(t)
                            sound_system.play('explosion')
                            break
            if math.hypot(t.x - CENTER[0], t.y - CENTER[1]) > MAX_DISTANCE_KBT * SCALE * 1.3:
                torpedoes.remove(t)

        explosions = [e for e in explosions if pygame.time.get_ticks() - e[2] < 650]
        if not targets and not torpedoes:
            game_active = False

    # === ОТРИСОВКА ===
    draw_chart(screen)
    
    for t in targets:
        draw_target(screen, t)
    
    for t in torpedoes:
        color = COLOR_TORPEDO_PHASE0 if t.phase == 0 else COLOR_TORPEDO_PHASE2
        pygame.draw.circle(screen, color, (int(t.x), int(t.y)), 6)
        rad = math.radians(t.bearing - 90)
        trail_x = t.x - 20 * math.cos(rad)
        trail_y = t.y - 20 * math.sin(rad)
        pygame.draw.line(screen, (150, 150, 255), (trail_x, trail_y), (t.x, t.y), 3)
        
        if selected_target and t.target_id == selected_target.id:
            draw_tactical_solution(screen, selected_target, t)

    if selected_target:
        rad = math.radians(selected_target.bearing - 90)
        x = CENTER[0] + selected_target.distance * SCALE * math.cos(rad)
        y = CENTER[1] + selected_target.distance * SCALE * math.sin(rad)
        pygame.draw.circle(screen, (255, 255, 0), (int(x), int(y)), 30, 3)

    # Статистика
    stats = [f"ЦЕЛЕЙ: {len(targets)}", f"ТОРПЕД: {len(torpedoes)}", f"ПОРАЖЕНИЙ: {hits}", f"ВРЕМЯ: {int(time_elapsed)}с"]
    for i, line in enumerate(stats):
        screen.blit(FONT_MEDIUM.render(line, True, COLOR_TEXT), (15, 15 + i * 25))

    # HUD в правом верхнем углу
    if selected_target:
        name_map = {"DESTROYER": "Эсминец", "FRIGATE": "Фрегат", "TRANSPORT": "Транспорт", "SUBMARINE": "ПЛ"}
        name = name_map.get(selected_target.target_type, "Цель")
        hud_lines = [
            f"ЦЕЛЬ: {name} Ц{selected_target.id}",
            f"Тип: {'ПЛ' if selected_target.is_submerged else 'Надводная'}",
            f"Пеленг: {selected_target.bearing:.1f}°",
            f"Дистанция: {selected_target.distance:.1f} кбт",
            f"Курс: {selected_target.course:.1f}°",
            f"Скорость: {selected_target.speed:.1f} уз"
        ]
        hud_width = 280
        hud_height = len(hud_lines) * 22 + 15
        pygame.draw.rect(screen, (200, 200, 200), (SCREEN_SIZE - hud_width - 15, 15, hud_width, hud_height), border_radius=8)
        for i, line in enumerate(hud_lines):
            screen.blit(FONT_SMALL.render(line, True, COLOR_TEXT), (SCREEN_SIZE - hud_width - 10, 20 + i * 22))
    
        print(f"ЦЕЛЬ: bearing={selected_target.bearing:.1f}, course={selected_target.course:.1f}")
        if selected_target:
            tx, ty = selected_target.get_position()
            print(f"  Позиция (кбт): x={tx:.2f}, y={ty:.2f}")
            rad = math.radians(selected_target.course - 90)
            print(f"  Вектор курса: dx={math.cos(rad):.2f}, dy={math.sin(rad):.2f}")

    pygame.display.flip()

pygame.quit()
sys.exit()