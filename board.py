# board.py - 棋盘类，负责绘制棋盘
# 包含木纹底色、网格线、九宫斜线、楚河汉界文字

import pygame
from constants import (
    ROWS, COLS,
    BOARD_MARGIN_LEFT, BOARD_MARGIN_TOP,
    BOARD_WIDTH, BOARD_HEIGHT, CELL_SIZE,
    COLOR_BOARD_BG, COLOR_BOARD_LINE, COLOR_TEXT_TITLE,
    BOARD_POSITIONS,
)


class Board:
    """中国象棋棋盘绘制"""

    def __init__(self):
        self.surface = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT))
        self._font_chuhe = None   # 楚河汉界字体
        self._build()

    def _build(self):
        """预渲染棋盘到 surface"""
        self.surface.fill(COLOR_BOARD_BG)

        # 绘制木纹纹理线
        self._draw_wood_grain()

        # 绘制棋盘网格
        self._draw_grid()

        # 绘制楚河汉界
        self._draw_river_text()

        # 绘制九宫斜线
        self._draw_palace_diagonals()

    def _draw_wood_grain(self):
        """模拟木纹纹理的线条"""
        import random
        for y in range(0, BOARD_HEIGHT, 8):
            alpha = random.randint(0, 15)
            color = (COLOR_BOARD_BG[0] + alpha,
                     COLOR_BOARD_BG[1] + alpha // 2,
                     COLOR_BOARD_BG[2])
            pygame.draw.line(self.surface, color,
                             (0, y), (BOARD_WIDTH, y), 1)

    def _draw_grid(self):
        """绘制 9×10 的交叉点棋盘线"""
        # 横线（10 条，row 0~9）
        for row in range(ROWS):
            x_start = BOARD_MARGIN_LEFT
            y = BOARD_MARGIN_TOP + row * CELL_SIZE
            x_end = BOARD_MARGIN_LEFT + (COLS - 1) * CELL_SIZE
            pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                             (x_start, y), (x_end, y), 2)

        # 竖线（9 条，col 0~8），需要分上半部和下半部（楚河汉界处断开）
        for col in range(COLS):
            x = BOARD_MARGIN_LEFT + col * CELL_SIZE
            # 上半部：row 0~4
            y_top_start = BOARD_MARGIN_TOP
            y_top_end = BOARD_MARGIN_TOP + 4 * CELL_SIZE
            pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                             (x, y_top_start), (x, y_top_end), 2)
            # 下半部：row 5~9
            y_bot_start = BOARD_MARGIN_TOP + 5 * CELL_SIZE
            y_bot_end = BOARD_MARGIN_TOP + 9 * CELL_SIZE
            pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                             (x, y_bot_start), (x, y_bot_end), 2)

        # 左右边界竖线（第0列和第8列）贯通全棋盘
        for col in (0, COLS - 1):
            x = BOARD_MARGIN_LEFT + col * CELL_SIZE
            y_start = BOARD_MARGIN_TOP
            y_end = BOARD_MARGIN_TOP + (ROWS - 1) * CELL_SIZE
            pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                             (x, y_start), (x, y_end), 2)

        # 绘制边框
        margin = 10
        pygame.draw.rect(self.surface, COLOR_BOARD_LINE,
                         (BOARD_MARGIN_LEFT - margin,
                          BOARD_MARGIN_TOP - margin,
                          (COLS - 1) * CELL_SIZE + 2 * margin,
                          (ROWS - 1) * CELL_SIZE + 2 * margin),
                         3)

    def _draw_river_text(self):
        """绘制「楚河 汉界」"""
        try:
            font = pygame.font.Font("C:/Windows/Fonts/simkai.ttf", 42)
        except Exception:
            try:
                font = pygame.font.Font("C:/Windows/Fonts/STXINGKA.TTF", 42)
            except Exception:
                font = pygame.font.Font(None, 36)

        self._font_chuhe = font

        # 楚河汉界位于 row=4 和 row=5 之间
        river_y = BOARD_MARGIN_TOP + 4.5 * CELL_SIZE

        # 左半部分「楚河」
        left_x = BOARD_MARGIN_LEFT + 1 * CELL_SIZE
        text_left = font.render("楚  河", True, COLOR_TEXT_TITLE)
        text_rect_left = text_left.get_rect(
            center=(left_x + 1.5 * CELL_SIZE, river_y))
        self.surface.blit(text_left, text_rect_left)

        # 右半部分「汉界」
        right_x = BOARD_MARGIN_LEFT + 5 * CELL_SIZE
        text_right = font.render("汉  界", True, COLOR_TEXT_TITLE)
        text_rect_right = text_right.get_rect(
            center=(right_x + 1.5 * CELL_SIZE, river_y))
        self.surface.blit(text_right, text_rect_right)

    def _draw_palace_diagonals(self):
        """绘制九宫斜线"""
        # 上方九宫（黑方）
        top_left = BOARD_POSITIONS[0][3]
        top_right = BOARD_POSITIONS[0][5]
        bot_left = BOARD_POSITIONS[2][3]
        bot_right = BOARD_POSITIONS[2][5]
        pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                         top_left, bot_right, 2)
        pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                         top_right, bot_left, 2)

        # 下方九宫（红方）
        top_left = BOARD_POSITIONS[7][3]
        top_right = BOARD_POSITIONS[7][5]
        bot_left = BOARD_POSITIONS[9][3]
        bot_right = BOARD_POSITIONS[9][5]
        pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                         top_left, bot_right, 2)
        pygame.draw.line(self.surface, COLOR_BOARD_LINE,
                         top_right, bot_left, 2)

    def draw(self, screen: pygame.Surface):
        """将棋盘绘制到屏幕上"""
        screen.blit(self.surface, (0, 0))
