# sound.py
import pygame
import math
import random

class SoundSystem:
    def __init__(self):
        self.sounds = {}
        try:
            self.sounds['sonar'] = pygame.mixer.Sound("sonar_ping.wav")
        except:
            self.sounds['sonar'] = self._generate_sonar_sound()
        try:
            self.sounds['shoot'] = pygame.mixer.Sound("torpedo_launch.wav")
        except:
            self.sounds['shoot'] = self._generate_torpedo_launch()
        try:
            self.sounds['explosion'] = pygame.mixer.Sound("explosion.wav")
        except:
            self.sounds['explosion'] = self._generate_explosion()
        
        # Всегда генерируем фоновый шум ПЛ
        try:
            self.sounds['ambient'] = pygame.mixer.Sound("submarine_ambient.wav")
        except:
            self.sounds['ambient'] = self._generate_ambient_noise()
        
        self.sounds['sonar'].set_volume(0.6)
        self.sounds['shoot'].set_volume(0.8)
        self.sounds['explosion'].set_volume(0.9)
        self.sounds['ambient'].set_volume(0.3)
        self.sounds['ambient'].play(-1)  # бесконечное воспроизведение

    def _generate_sonar_sound(self):
        sr = 44100
        dur = 0.3
        t = [i / sr for i in range(int(sr * dur))]
        data = []
        for i in t:
            amp = 0.8 * math.exp(-i * 15)
            s = int(amp * math.sin(2 * math.pi * 2000 * i) * 32767)
            data.append(s & 0xff)
            data.append((s >> 8) & 0xff)
        return pygame.mixer.Sound(buffer=bytes(data))

    def _generate_torpedo_launch(self):
        # Короткий свист: быстро убывающая частота
        sr = 44100
        dur = 0.25
        t = [i / sr for i in range(int(sr * dur))]
        data = []
        for i in t:
            # Частота от 2500 Гц до 800 Гц
            freq = 2500 - i * 6800
            # Амплитуда быстро затухает
            amp = max(0.0, 1.0 - i * 6) * 0.8
            s = int(amp * math.sin(2 * math.pi * freq * i) * 32767)
            data.append(s & 0xff)
            data.append((s >> 8) & 0xff)
        return pygame.mixer.Sound(buffer=bytes(data))

    def _generate_explosion(self):
        sr = 44100
        dur = 0.8
        t = [i / sr for i in range(int(sr * dur))]
        data = []
        for i in t:
            amp = 0.9 * math.exp(-i * 8) * (random.random() - 0.5) * 2
            s = int(amp * 32767)
            data.append(s & 0xff)
            data.append((s >> 8) & 0xff)
        return pygame.mixer.Sound(buffer=bytes(data))

    def _generate_ambient_noise(self):
        # Низкочастотный белый шум — имитация подводного фона
        sr = 44100
        dur = 3.0
        t = [i / sr for i in range(int(sr * dur))]
        data = []
        prev = 0.0
        for i in t:
            noise = (random.random() - 0.5) * 2
            # Простой низкочастотный фильтр
            filtered = 0.92 * prev + 0.08 * noise
            prev = filtered
            s = int(filtered * 0.25 * 32767)
            data.append(s & 0xff)
            data.append((s >> 8) & 0xff)
        return pygame.mixer.Sound(buffer=bytes(data))

    def play(self, name: str):
        if name in self.sounds:
            self.sounds[name].play()