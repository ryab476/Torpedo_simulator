# graphics.py
import math
import pygame
from config import *
from models import Target, Torpedo

def draw_chart(surface):
    surface.fill(COLOR_BACKGROUND)
    for dist in range(40, MAX_DISTANCE_KBT + 1, 40):
        r = dist * SCALE
        pygame.draw.circle(surface, COLOR_LINES, CENTER, int(r), 1)
    for bearing in range(0, 360, 10):
        rad = math.radians(bearing - 90)
        x_end = CENTER[0] + MAX_DISTANCE_KBT * SCALE * math.cos(rad)
        y_end = CENTER[1] + MAX_DISTANCE_KBT * SCALE * math.sin(rad)
        pygame.draw.line(surface, COLOR_LINES, CENTER, (x_end, y_end), 1)
        r_text = MAX_DISTANCE_KBT * SCALE * 0.92
        x_text = CENTER[0] + r_text * math.cos(rad)
        y_text = CENTER[1] + r_text * math.sin(rad)
        if bearing % 90 == 0:
            text = FONT_MEDIUM.render(f"{bearing}°", True, COLOR_TEXT)
            dist_text = FONT_SMALL.render(f"{MAX_DISTANCE_KBT} кбт", True, COLOR_TEXT)
            positions = {
                0: (x_text - 15, y_text - 35, x_text - 30, y_text - 18),
                90: (x_text + 12, y_text - 10, x_text + 12, y_text + 8),
                180: (x_text - 15, y_text + 20, x_text - 30, y_text + 38),
                270: (x_text - 50, y_text - 10, x_text - 70, y_text + 8)
            }
            x1, y1, x2, y2 = positions[bearing]
            surface.blit(text, (x1, y1))
            surface.blit(dist_text, (x2, y2))
        else:
            text = FONT_SMALL.render(str(bearing), True, COLOR_TEXT)
            surface.blit(text, (x_text - 10, y_text - 7))
    pygame.draw.circle(surface, COLOR_PL, CENTER, 12)
    pygame.draw.circle(surface, (255, 255, 255), CENTER, 7)
    nose_rad = math.radians(0 - 90)
    nose_x = CENTER[0] + 18 * math.cos(nose_rad)
    nose_y = CENTER[1] + 18 * math.sin(nose_rad)
    pygame.draw.line(surface, (255, 255, 255), CENTER, (nose_x, nose_y), 4)

def draw_sonar_beam(surface, sonar_angle: float):
    """Луч гидролокатора: вращение по часовой стрелке с зелёной засветкой"""
    rad = math.radians(sonar_angle - 90)
    end_x = CENTER[0] + MAX_DISTANCE_KBT * SCALE * math.cos(rad)
    end_y = CENTER[1] + MAX_DISTANCE_KBT * SCALE * math.sin(rad)
    
    # Ярко-зелёный луч (#00FF00)
    pygame.draw.line(surface, (0, 255, 0), CENTER, (end_x, end_y), 2)
    
    # Засветка (15° ширины, затухающая по часовой стрелке)
    for offset in range(1, 16):
        trail_angle = (sonar_angle - offset) % 360  # ← минус для часовой стрелки
        trail_rad = math.radians(trail_angle - 90)
        tx = CENTER[0] + MAX_DISTANCE_KBT * SCALE * math.cos(trail_rad)
        ty = CENTER[1] + MAX_DISTANCE_KBT * SCALE * math.sin(trail_rad)
        
        alpha = 200 - offset * 12
        if alpha > 0:
            pygame.draw.line(surface, (0, alpha, 0), CENTER, (tx, ty), 1)  # зелёный градиент

def draw_target(surface, target: Target):
    rad = math.radians(target.bearing - 90)
    x = CENTER[0] + target.distance * SCALE * math.cos(rad)
    y = CENTER[1] + target.distance * SCALE * math.sin(rad)

    if not target.is_classified:
        # Рисуем "колокол" — зелёный треугольник
        draw_bell_icon(surface, x, y)
    else:
        # Рисуем обычный значок
        draw_target_icon(surface, target, x, y)

def draw_bell_icon(surface, x: float, y: float):
    """Колокол — зелёный треугольник (имитация пеленга)"""
    points = [
        (x, y - 8),      # вершина
        (x - 6, y + 6),  # левый низ
        (x + 6, y + 6)   # правый низ
    ]
    pygame.draw.polygon(surface, (0, 255, 0), points)

def draw_target_icon(surface, target: Target, x: float, y: float):
    if target.target_type == "SUBMARINE":
        pygame.draw.ellipse(surface, (150, 150, 150), (x - 7, y - 3.5, 14, 7))
        pygame.draw.rect(surface, (150, 150, 150), (x - 4, y - 7.5, 8, 5))
        # Чёрная точка в носу
        nx = x + 6 * math.sin(math.radians(target.course))
        ny = y - 6 * math.cos(math.radians(target.course))
        pygame.draw.circle(surface, (0, 0, 0), (int(nx), int(ny)), 3)
        return

    # Надводные: прямоугольник, ориентированный по курсу
    width = 16
    length = 16 if target.target_type in ["DESTROYER", "FRIGATE"] else 32
    color = (0, 100, 255) if target.target_type in ["DESTROYER", "FRIGATE"] else (139, 69, 19)

    # Базовые точки: нос вправо (0° в pygame = восток)
    points = [
        (x + length//2, y),           # нос (вправо)
        (x, y - width//2),            # левый борт
        (x - length//2, y),           # корма
        (x, y + width//2)             # правый борт
    ]

    # Поворот на курс (в морской системе: курс 0° = север → в pygame это -90°)
    course_rad = math.radians(target.course - 90)
    cos_a = math.cos(course_rad)
    sin_a = math.sin(course_rad)

    rotated_points = []
    for px, py in points:
        dx, dy = px - x, py - y
        rx = x + dx * cos_a - dy * sin_a
        ry = y + dx * sin_a + dy * cos_a
        rotated_points.append((rx, ry))

    pygame.draw.polygon(surface, color, rotated_points)

    # Чёрная точка в носу
    nose_x = x + (length//2 + 4) * cos_a
    nose_y = y + (length//2 + 4) * sin_a
    pygame.draw.circle(surface, (0, 0, 0), (int(nose_x), int(nose_y)), 3)


def get_direction_vector(course: float) -> tuple[float, float]:
    """Возвращает вектор направления (dx, dy) в системе X=восток, Y=юг"""
    rad = math.radians(course)
    dx = math.sin(rad)   # X = sin(курс)
    dy = -math.cos(rad)  # Y = -cos(курс) — потому что Y вниз
    return dx, dy


def get_nose_point(x: float, y: float, course: float) -> tuple[float, float]:
    dx, dy = get_direction_vector(course)
    return x + 6 * dx, y + 6 * dy

def draw_tactical_solution(surface, target: Target, torpedo: Torpedo):
    if torpedo.approach_point:
        ax, ay = torpedo.approach_point
        apx, apy = CENTER[0] + ax * SCALE, CENTER[1] + ay * SCALE
        pygame.draw.line(surface, COLOR_LEAD_LINE, CENTER, (apx, apy), 2)
        
        if torpedo.entry_point:
            ex, ey = torpedo.entry_point
            ex_screen = CENTER[0] + ex * SCALE
            ey_screen = CENTER[1] + ey * SCALE
            pygame.draw.circle(surface, COLOR_KIELWATER_LINE, (int(ex_screen), int(ey_screen)), 10, 2)
            pygame.draw.circle(surface, (255, 0, 255), (int(apx), int(apy)), 10, 3)
            surface.blit(FONT_SMALL.render("Старт подхода", True, (255, 0, 255)), (apx + 10, apy - 15))