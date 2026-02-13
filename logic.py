# logic.py
import math

def calculate_approach(target_bearing: float, target_distance: float, target_course: float) -> tuple:
    """Возвращает: (launch_bearing, approach_point, entry_point)"""
    # 1. Позиция цели (X=восток, Y=юг)
    rad_bearing = math.radians(target_bearing - 90)
    tx = target_distance * math.cos(rad_bearing)
    ty = target_distance * math.sin(rad_bearing)

    # 2. Вектор скорости в системе X=восток, Y=юг
    course_rad = math.radians(target_course)
    vx = math.cos(course_rad)   # восток
    vy = -math.sin(course_rad)  # юг (минус, потому что sin → север)

    # 3. Точка входа — за кормой
    entry_x = tx - 1.5 * vx
    entry_y = ty - 1.5 * vy

    # 4. Точка старта подхода — 70% от ПЛ к точке входа
    approach_x = entry_x * 0.7
    approach_y = entry_y * 0.7

    # 5. УУ пуска: морской пеленг на фиолетовую точку
    launch_bearing = (math.degrees(math.atan2(approach_x, -approach_y)) + 360) % 360

    return launch_bearing, (approach_x, approach_y), (entry_x, entry_y)

def find_target_by_id(targets, target_id):
    for t in targets:
        if t.id == target_id:
            return t
    return None