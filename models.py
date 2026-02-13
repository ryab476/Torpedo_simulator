# models.py
import math
from dataclasses import dataclass
from typing import Optional, Tuple
from config import CENTER, SCALE, TORPEDO_SPEED
from utils import find_target_by_id

@dataclass
class Target:
    bearing: float
    distance: float
    course: float
    speed: float
    target_type: str
    id: int
    is_submerged: bool = False
    is_classified: bool = False  # False = колокол, True = значок

    def get_position(self) -> Tuple[float, float]:
        """Получение координат в кбт (X=восток, Y=юг)"""
        rad = math.radians(self.bearing - 90)
        return (self.distance * math.cos(rad), self.distance * math.sin(rad))

    def update(self, dt: float):
        x, y = self.get_position()
        
        # Движение в направлении курса (морская система)
        course_rad = math.radians(self.course)
        dx = self.speed * 0.04 * dt * math.sin(course_rad)   # X = sin(курс)
        dy = self.speed * 0.04 * dt * (-math.cos(course_rad)) # Y = -cos(курс)
        
        x += dx
        y += dy
        
        self.distance = math.hypot(x, y)
        if self.distance > 0:
            self.bearing = (math.degrees(math.atan2(x, -y)) + 360) % 360
        else:
            self.bearing = 0.0

        # Обновляем флаг отображения: колокол только на 245-250 кбт
        self.is_classified = not (245 <= self.distance <= 250)

@dataclass
class Torpedo:
    bearing: float
    x: float = CENTER[0]
    y: float = CENTER[1]
    speed: float = TORPEDO_SPEED
    target_id: Optional[int] = None
    target_type: str = ""
    phase: int = 0
    entry_point: Optional[Tuple[float, float]] = None
    approach_point: Optional[Tuple[float, float]] = None
    kiel_bearing: float = 0.0
    target_entry_x: float = 0.0
    target_entry_y: float = 0.0

    def calculate_trajectory(self, target: Target):
        if not target:
            return

        # === Стрельба по ПЛ: прямой выстрел ===
        if target.is_submerged:
            self.bearing = target.bearing  # УУ = пеленг цели
            self.phase = 2                 # сразу в фазу 2 (прямая траектория)
            self.kiel_bearing = target.bearing  # не используется, но для совместимости
            self.entry_point = None
            self.approach_point = None
            return

        # === Стрельба по НК: с входом в кильватер ===
        tx, ty = target.get_position()
        course_rad = math.radians(target.course)
        kiel_rad = course_rad + math.pi
        entry_x = tx + 1.5 * math.cos(kiel_rad)
        entry_y = ty + 1.5 * math.sin(kiel_rad)

        entry_angle = math.atan2(entry_y, entry_x)

        delta = (target.course - target.bearing) % 360
        if delta > 180:
            delta -= 360
        is_left_bow = delta < 0

        offset = math.radians(15.0)
        if is_left_bow:
            approach_angle = entry_angle - offset
        else:
            approach_angle = entry_angle + offset

        entry_dist = math.hypot(entry_x, entry_y)
        approach_dist = 0.7 * entry_dist
        approach_x = approach_dist * math.cos(approach_angle)
        approach_y = approach_dist * math.sin(approach_angle)

        launch_bearing = (math.degrees(math.atan2(approach_x, -approach_y)) + 360) % 360

        self.bearing = launch_bearing
        self.entry_point = (entry_x, entry_y)
        self.approach_point = (approach_x, approach_y)
        self.phase = 0

    def update(self, dt: float, targets: list):
        if self.phase == 0:
            rad = math.radians(self.bearing - 90)
            self.x += self.speed * dt * SCALE * math.cos(rad)
            self.y += self.speed * dt * SCALE * math.sin(rad)

            if self.approach_point:
                ap_x = CENTER[0] + self.approach_point[0] * SCALE
                ap_y = CENTER[1] + self.approach_point[1] * SCALE
                if math.hypot(self.x - ap_x, self.y - ap_y) < 10:
                    self.phase = 1
                    if self.entry_point:
                        self.target_entry_x, self.target_entry_y = (
                            CENTER[0] + self.entry_point[0] * SCALE,
                            CENTER[1] + self.entry_point[1] * SCALE
                        )

        elif self.phase == 1:
            dx, dy = self.target_entry_x - self.x, self.target_entry_y - self.y
            dist = math.hypot(dx, dy)
            if dist > 0.5:
                rad = math.atan2(dy, dx)
                self.x += self.speed * dt * SCALE * math.cos(rad)
                self.y += self.speed * dt * SCALE * math.sin(rad)
            else:
                self.phase = 2
                target = find_target_by_id(targets, self.target_id)
                if target:
                    self.kiel_bearing = (target.course + 180) % 360
                else:
                    self.kiel_bearing = self.bearing

        elif self.phase == 2:
            rad = math.radians(self.kiel_bearing - 90)
            self.x += self.speed * dt * SCALE * math.cos(rad)
            self.y += self.speed * dt * SCALE * math.sin(rad)