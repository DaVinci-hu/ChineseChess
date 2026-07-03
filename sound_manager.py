# sound_manager.py - 音效加载与播放管理


import os
import sys
import pygame

# 音效目录：项目下的 sounds 文件夹（exe 打包时自动指向临时解压目录）
if getattr(sys, 'frozen', False):
    SOUND_DIR = os.path.join(sys._MEIPASS, "sounds")
else:
    SOUND_DIR = os.path.join(os.path.dirname(__file__), "sounds")


class SoundManager:
    """管理所有游戏音效的加载与播放"""

    def __init__(self):
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        self.sounds = {}
        self.opening_sounds = {}
        self._load_sounds()
        self._load_opening_sounds()

    def _load_sounds(self):
        """加载基础音效（move/capture/check/win/lose/opening）"""
        sound_files = {
            "move":    "move.wav",
            "capture": "capture.wav",
            "check":   "check.wav",
            "win":     "win.wav",
            "lose":    "lose.wav",
            "opening": "opening.wav",
        }
        for key, filename in sound_files.items():
            filepath = os.path.join(SOUND_DIR, filename)
            if os.path.exists(filepath):
                self.sounds[key] = pygame.mixer.Sound(filepath)

    def _load_opening_sounds(self):
        """加载开局音效（仅使用外部文件）"""
        opening_names = [
            "当头炮", "仙人指路", "飞象局",
            "过宫炮", "起马局"
        ]
        for name in opening_names:
            filepath = os.path.join(SOUND_DIR, f"opening_{name}.wav")
            if os.path.exists(filepath):
                self.opening_sounds[name] = pygame.mixer.Sound(filepath)

    def play(self, sound_key: str):
        """播放指定音效（无文件则静默跳过）"""
        if sound_key in self.sounds:
            self.sounds[sound_key].play()

    def play_opening(self, opening_name: str):
        """播放开局语音（无文件则静默跳过）"""
        if opening_name in self.opening_sounds:
            self.opening_sounds[opening_name].play()
        else:
            self.play("opening")
