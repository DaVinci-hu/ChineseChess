# ui.py - UI 绘制模块
# 负责棋子、选中效果、走法提示、动画、右侧面板等所有界面绘制

import math
import pygame
from constants import (
    BOARD_WIDTH, BOARD_HEIGHT, WINDOW_WIDTH, WINDOW_HEIGHT,
    PIECE_RADIUS, PIECE_LIFT_Y, PIECE_SHADOW_OFFSET,
    PANEL_X, PANEL_WIDTH,
    COLOR_BG, COLOR_PANEL_BG, COLOR_PANEL_BORDER,
    COLOR_TEXT_NORMAL, COLOR_TEXT_TITLE,
    COLOR_BUTTON_BG, COLOR_BUTTON_HOVER, COLOR_BUTTON_TEXT,
    COLOR_MOVE_HINT, COLOR_CAPTURE_HINT,
    COLOR_CHECK_WARNING,
    COLOR_SELECTED_RING,
    BOARD_POSITIONS, CELL_SIZE,
    GameState,
)
from pieces import Piece, find_piece_at


# 尝试加载楷体/行书字体
def _load_font(size: int):
    """加载字体，优先楷体"""
    paths = [
        "C:/Windows/Fonts/simkai.ttf",
        "C:/Windows/Fonts/STXINGKA.TTF",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyh.ttc",
    ]
    for path in paths:
        try:
            return pygame.font.Font(path, size)
        except Exception:
            continue
    return pygame.font.Font(None, size)


class UIManager:
    """UI 管理器：统一管理所有绘制元素"""

    def __init__(self):
        self.font_piece = _load_font(34)      # 棋子文字
        self.font_small = _load_font(18)       # 小字
        self.font_normal = _load_font(22)      # 普通文字
        self.font_title = _load_font(26)       # 标题
        self.font_big = _load_font(56)         # 游戏结束大字
        self.font_history = _load_font(14)     # 走法历史小字

        # 右侧面板按钮区域
        btn_width = max(PANEL_WIDTH - 14, 120)
        self.undo_button_rect = pygame.Rect(
            PANEL_X + 7, WINDOW_HEIGHT - 160,
            btn_width, 38
        )
        self.restart_button_rect = pygame.Rect(
            PANEL_X + 7, WINDOW_HEIGHT - 112,
            btn_width, 38
        )
        self.mode_button_rect = pygame.Rect(
            PANEL_X + 7, WINDOW_HEIGHT - 66,
            btn_width, 38
        )

        # 动画相关
        self.animating = False
        self.anim_start_time = 0
        self.anim_duration = 0
        self.anim_piece = None
        self.anim_from_pos = (0, 0)
        self.anim_to_pos = (0, 0)
        self.anim_captured_piece = None  # 被吃的棋子
        self.anim_type = "move"  # "move" / "capture"

        # 选中提示
        self.selected_piece = None
        self.legal_moves = []  # [(row, col, is_capture), ...]

        # 当前走棋方
        self.current_turn = "red"

        # 将军状态
        self.in_check = False

        # 游戏结束信息
        self.game_over_msg = ""
        self.game_over_color = ""

        # 开局信息
        self.opening_names = []

        # 鼠标位置（用于按钮 hover）
        self.mouse_pos = (0, 0)

        # 游戏模式
        self.game_mode = "pvp"

        # AI 思考状态
        self.ai_thinking = False

        # 走法历史
        self.move_history_entries = []   # [(round_no, red_desc, black_desc), ...]
        self.move_history_scroll = 0
        self.move_history_max_visible = 20

        # 滚动条区域
        self.history_rect = pygame.Rect(PANEL_X + 5, 155, PANEL_WIDTH - 10, 440)

    # ============================================================
    #  棋子绘制
    # ============================================================

    def draw_piece(self, screen: pygame.Surface, piece: Piece,
                   highlight: bool = False):
        """绘制单个棋子"""
        px, py = piece.get_pixel_pos()
        r = piece.radius

        # 阴影
        shadow_surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(shadow_surf, (0, 0, 0, 80),
                           (r + 2, r + 2 + PIECE_SHADOW_OFFSET), r)
        screen.blit(shadow_surf, (px - r - 2, py - r - 2))

        # 主体圆盘
        pygame.draw.circle(screen, piece.bg_color, (int(px), int(py)), r)
        # 边框
        pygame.draw.circle(screen, (60, 30, 10), (int(px), int(py)), r, 2)

        # 高光（上半弧）
        highlight_rect = pygame.Rect(px - r + 4, py - r + 4, r * 2 - 8, r)
        pygame.draw.ellipse(screen, piece.highlight_color, highlight_rect, 2)

        # 阴影（下半弧）
        shadow_rect = pygame.Rect(px - r + 4, py + 2, r * 2 - 8, r - 4)
        pygame.draw.ellipse(screen, piece.shadow_color, shadow_rect)

        # 选中光环
        if highlight:
            pygame.draw.circle(screen, COLOR_SELECTED_RING,
                               (int(px), int(py)), r + 4, 3)

        # 棋子文字
        text_surf = self.font_piece.render(piece.display_char, True,
                                           piece.text_color)
        text_rect = text_surf.get_rect(center=(px, py))
        screen.blit(text_surf, text_rect)

    def draw_pieces(self, screen: pygame.Surface, pieces: list):
        """绘制所有棋子"""
        for p in pieces:
            if not p.is_alive:
                continue
            is_selected = (self.selected_piece is p)
            self.draw_piece(screen, p, highlight=is_selected)

    # ============================================================
    #  走法提示
    # ============================================================

    def draw_move_hints(self, screen: pygame.Surface):
        """在棋盘上绘制合法走法提示"""
        for row, col, is_capture in self.legal_moves:
            pos = BOARD_POSITIONS[row][col]
            px, py = pos[0], pos[1]

            if is_capture:
                # 红色圆环（可吃子）
                pygame.draw.circle(screen, (255, 60, 60, 200),
                                   (px, py), 12, 3)
            else:
                # 半透明绿色圆点（可移动）
                hint_surf = pygame.Surface((16, 16), pygame.SRCALPHA)
                pygame.draw.circle(hint_surf, COLOR_MOVE_HINT,
                                   (8, 8), 8)
                screen.blit(hint_surf, (px - 8, py - 8))

    # ============================================================
    #  右侧面板
    # ============================================================

    def draw_panel(self, screen: pygame.Surface):
        """绘制右侧信息面板"""
        # 面板背景
        pygame.draw.rect(screen, COLOR_PANEL_BG,
                         (PANEL_X, 0, PANEL_WIDTH, WINDOW_HEIGHT))
        pygame.draw.rect(screen, COLOR_PANEL_BORDER,
                         (PANEL_X, 0, PANEL_WIDTH, WINDOW_HEIGHT), 2)

        y = 20
        line_h = 28

        # 标题
        title = self.font_title.render("中国象棋", True, COLOR_TEXT_TITLE)
        screen.blit(title, (PANEL_X + (PANEL_WIDTH - title.get_width()) // 2, y))
        y += 50

        # 分割线
        pygame.draw.line(screen, COLOR_TEXT_TITLE,
                         (PANEL_X + 5, y), (PANEL_X + PANEL_WIDTH - 5, y), 1)
        y += 15

        # 走棋方
        if self.ai_thinking:
            turn_text = "AI 思考中..."
            turn_color = (80, 80, 180)
        else:
            turn_text = "红方走棋" if self.current_turn == "red" else "黑方走棋"
            turn_color = (200, 40, 40) if self.current_turn == "red" else (30, 30, 30)
        t_surf = self.font_normal.render(turn_text, True, turn_color)
        screen.blit(t_surf, (PANEL_X + 8, y))
        y += line_h + 5

        # 将军状态
        if self.in_check:
            check_surf = self.font_normal.render("将军！", True, COLOR_CHECK_WARNING)
            screen.blit(check_surf, (PANEL_X + 8, y))
            y += line_h + 5

        # 游戏结束
        game_over_end_y = y
        if self.game_over_msg:
            y += 5
            # 分隔线
            pygame.draw.line(screen, COLOR_CHECK_WARNING,
                             (PANEL_X + 5, y), (PANEL_X + PANEL_WIDTH - 5, y), 2)
            y += 12
            # 分行显示获胜信息
            parts = self.game_over_msg.split("（")
            main_msg = parts[0]
            detail = "（" + parts[1] if len(parts) > 1 else ""
            over_surf = self.font_title.render(main_msg, True, (200, 30, 30))
            over_x = PANEL_X + (PANEL_WIDTH - over_surf.get_width()) // 2
            screen.blit(over_surf, (over_x, y))
            y += over_surf.get_height() + 5
            if detail:
                det_surf = self.font_small.render(detail, True, (180, 40, 40))
                det_x = PANEL_X + (PANEL_WIDTH - det_surf.get_width()) // 2
                screen.blit(det_surf, (det_x, y))
                y += det_surf.get_height() + 5
            game_over_end_y = y

        y += 5

        # 开局信息（紧凑显示在游戏结束信息之后）
        if self.opening_names:
            pygame.draw.line(screen, COLOR_TEXT_TITLE,
                             (PANEL_X + 5, y), (PANEL_X + PANEL_WIDTH - 5, y), 1)
            y += 10
            op_title = self.font_small.render("开局：", True, COLOR_TEXT_NORMAL)
            screen.blit(op_title, (PANEL_X + 8, y))
            y += 22
            for name in self.opening_names:
                name_surf = self.font_small.render(f"● {name}", True, (80, 40, 10))
                screen.blit(name_surf, (PANEL_X + 8, y))
                y += 20
            y += 5

        # 区域分隔线
        pygame.draw.line(screen, COLOR_TEXT_TITLE,
                         (PANEL_X + 5, y), (PANEL_X + PANEL_WIDTH - 5, y), 1)
        y += 10

        # === 走法历史列表 ===
        history_label = self.font_small.render("走法历史", True, COLOR_TEXT_TITLE)
        screen.blit(history_label, (PANEL_X + 8, y))
        y += 22

        if self.move_history_entries:
            # 裁剪区域
            clip_rect = pygame.Rect(PANEL_X + 5, y, PANEL_WIDTH - 10, 440 - (y - 155))
            screen.set_clip(clip_rect)
            history_y = y
            row_h = 19
            max_visible = clip_rect.height // row_h
            total_entries = len(self.move_history_entries)
            # 自动滚动到最新
            if self.move_history_scroll < max(0, total_entries - max_visible):
                self.move_history_scroll = max(0, total_entries - max_visible)
            start = max(0, total_entries - max_visible)
            if self.move_history_scroll > start:
                self.move_history_scroll = start
            start = self.move_history_scroll
            for i in range(start, min(total_entries, start + max_visible)):
                entry = self.move_history_entries[i]
                round_no = entry[0]
                red_text = entry[1] if entry[1] else ""
                black_text = entry[2] if len(entry) > 2 and entry[2] else ""
                line = f"{round_no}. {red_text}"
                if black_text:
                    line += f"  {black_text}"
                color = COLOR_TEXT_NORMAL
                t_surf = self.font_history.render(line, True, color)
                screen.blit(t_surf, (PANEL_X + 8, history_y))
                history_y += row_h
            screen.set_clip(None)

        # 按钮区域（面板底部）
        self._draw_button(screen, "悔棋", self.undo_button_rect)
        self._draw_button(screen, "重新开始", self.restart_button_rect)

        # 模式切换按钮
        mode_text = "切换为人人对战" if self.game_mode == "pve" else "切换为人机对战"
        self._draw_mode_button(screen, mode_text, self.mode_button_rect)

    def draw_game_over_overlay(self, screen: pygame.Surface):
        """在棋盘中央叠加半透明背景和大号获胜文字"""
        if not self.game_over_msg:
            return
        # 半透明遮罩
        overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        screen.blit(overlay, (0, 0))

        # 获胜大字
        parts = self.game_over_msg.split("（")
        main_msg = parts[0].strip()
        detail = "（" + parts[1].strip() if len(parts) > 1 else ""

        text_surf = self.font_big.render(main_msg, True, (255, 215, 0))
        text_rect = text_surf.get_rect(
            center=(BOARD_WIDTH // 2, BOARD_HEIGHT // 2 - 30))
        # 文字描边
        outline_surf = self.font_big.render(main_msg, True, (80, 20, 0))
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            screen.blit(outline_surf, text_rect.move(dx, dy))
        screen.blit(text_surf, text_rect)

        if detail:
            det_surf = self.font_title.render(detail, True, (255, 200, 100))
            det_rect = det_surf.get_rect(
                center=(BOARD_WIDTH // 2, BOARD_HEIGHT // 2 + 30))
            screen.blit(det_surf, det_rect)

    def _draw_button(self, screen: pygame.Surface, text: str,
                     rect: pygame.Rect):
        """绘制按钮"""
        mx, my = self.mouse_pos
        hover = rect.collidepoint(mx, my)
        bg = COLOR_BUTTON_HOVER if hover else COLOR_BUTTON_BG
        pygame.draw.rect(screen, bg, rect, border_radius=6)
        pygame.draw.rect(screen, COLOR_PANEL_BORDER, rect, 2, border_radius=6)
        t_surf = self.font_small.render(text, True, COLOR_BUTTON_TEXT)
        t_rect = t_surf.get_rect(center=rect.center)
        screen.blit(t_surf, t_rect)

    def _draw_mode_button(self, screen: pygame.Surface, text: str,
                          rect: pygame.Rect):
        """绘制模式切换按钮（绿底风格）"""
        mx, my = self.mouse_pos
        hover = rect.collidepoint(mx, my)
        bg = (80, 150, 80) if not hover else (100, 180, 100)
        pygame.draw.rect(screen, bg, rect, border_radius=6)
        pygame.draw.rect(screen, COLOR_PANEL_BORDER, rect, 2, border_radius=6)
        t_surf = self.font_small.render(text, True, COLOR_BUTTON_TEXT)
        t_rect = t_surf.get_rect(center=rect.center)
        screen.blit(t_surf, t_rect)

    def check_button_click(self, pos: tuple) -> str:
        """检查是否点击了按钮，返回按钮类型"""
        x, y = pos
        if self.undo_button_rect.collidepoint(x, y):
            return "undo"
        if self.restart_button_rect.collidepoint(x, y):
            return "restart"
        if self.mode_button_rect.collidepoint(x, y):
            return "mode"
        return ""

    def handle_scroll(self, pos: tuple, scroll_y: int):
        """处理鼠标滚轮（用于走法历史滚动）"""
        x, y = pos
        if self.history_rect.collidepoint(x, y):
            self.move_history_scroll = max(0, self.move_history_scroll - scroll_y)

    # ============================================================
    #  走法转中文棋谱
    # ============================================================

    @staticmethod
    def move_to_chinese(piece, from_row, from_col, to_row, to_col):
        """将走法转换为中文棋谱记法"""
        piece_name = piece.display_char

        if piece.color == "red":
            col_names = "九八七六五四三二一"
            opp_dir = -1  # 红方前进 row 减小
        else:
            col_names = "123456789"
            opp_dir = 1   # 黑方前进 row 增大

        from_name = col_names[from_col]
        is_forward = (to_row - from_row) * opp_dir < 0

        if piece.piece_type in ("rook", "cannon", "king", "pawn"):
            # 直线棋子：进/退加步数，平移加目标列
            if to_row == from_row:
                direction = "平"
                to_name = col_names[to_col]
            elif (to_row - from_row) * opp_dir < 0:
                direction = "进"
                to_name = col_names[to_col] if piece.piece_type in ("king", "pawn") else str(abs(to_row - from_row))
            else:
                direction = "退"
                to_name = col_names[to_col] if piece.piece_type in ("king", "pawn") else str(abs(to_row - from_row))
        else:
            # 斜线棋子：进/退加目标列
            if (to_row - from_row) * opp_dir < 0:
                direction = "进"
            else:
                direction = "退"
            to_name = col_names[to_col]

        return f"{piece_name}{from_name}{direction}{to_name}"

    def add_move_to_history(self, desc: str, color: str):
        """添加一条走法到历史列表"""
        if color == "red":
            round_no = len(self.move_history_entries) + 1
            self.move_history_entries.append([round_no, desc, ""])
        else:
            if self.move_history_entries:
                self.move_history_entries[-1][2] = desc

    def pop_move_from_history(self):
        """悔棋时移除最近一条走法"""
        if not self.move_history_entries:
            return
        if self.move_history_entries[-1][2]:
            # 当前回合黑方已走，仅清除黑方走法
            self.move_history_entries[-1][2] = ""
        else:
            # 当前回合只有红方走法，清除整个回合
            self.move_history_entries.pop()

    # ============================================================
    #  棋盘坐标转换
    # ============================================================

    @staticmethod
    def pixel_to_board(px: int, py: int) -> tuple:
        """将像素坐标转换为棋盘行列坐标，返回 (row, col) 或 None"""
        from constants import BOARD_MARGIN_LEFT, BOARD_MARGIN_TOP, CELL_SIZE, ROWS, COLS
        # 计算最近的行列
        col = round((px - BOARD_MARGIN_LEFT) / CELL_SIZE)
        row = round((py - BOARD_MARGIN_TOP) / CELL_SIZE)

        if not (0 <= row < ROWS and 0 <= col < COLS):
            return None

        # 验证点击位置是否足够接近交叉点
        cx = BOARD_MARGIN_LEFT + col * CELL_SIZE
        cy = BOARD_MARGIN_TOP + row * CELL_SIZE
        dist = math.sqrt((px - cx) ** 2 + (py - cy) ** 2)
        if dist > PIECE_RADIUS + 5:
            return None

        return (row, col)

    # ============================================================
    #  动画系统
    # ============================================================

    def start_move_animation(self, piece, from_pos, to_pos,
                             duration: float = 0.2,
                             captured_piece=None):
        """启动移动动画"""
        self.animating = True
        self.anim_type = "move"
        self.anim_piece = piece
        self.anim_from_pos = from_pos
        self.anim_to_pos = to_pos
        self.anim_duration = duration
        self.anim_start_time = pygame.time.get_ticks() / 1000.0
        self.anim_captured_piece = captured_piece

    def update_animation(self, current_time: float):
        """更新动画状态，返回 True 表示动画仍在进行"""
        if not self.animating:
            return False

        elapsed = current_time - self.anim_start_time
        progress = min(elapsed / self.anim_duration, 1.0)

        # 缓动函数 ease_out_quad: t => 1 - (1-t)^2
        eased = 1.0 - (1.0 - progress) * (1.0 - progress)

        from_x, from_y = self.anim_from_pos
        to_x, to_y = self.anim_to_pos

        cur_x = from_x + (to_x - from_x) * eased
        cur_y = from_y + (to_y - from_y) * eased

        # 前一半悬空，后一半落下
        if progress < 0.5:
            lift = -PIECE_LIFT_Y * (1.0 - progress * 2)
        else:
            lift = 0

        self.anim_piece.set_draw_pos(cur_x, cur_y)
        self.anim_piece.lift_offset = int(lift)

        if progress >= 1.0:
            self.animating = False
            self.anim_piece.lift_offset = 0
            # 动画结束后不在这里更新 row/col，由调用者处理
            return False

        return True

    def update_mouse(self, pos: tuple):
        """更新鼠标位置"""
        self.mouse_pos = pos

    def set_state(self, selected_piece=None, legal_moves=None,
                  current_turn="red", in_check=False):
        """批量更新 UI 状态"""
        self.selected_piece = selected_piece
        self.legal_moves = legal_moves or []
        self.current_turn = current_turn
        self.in_check = in_check

    def set_game_over(self, msg: str, winner_color: str):
        """设置游戏结束信息"""
        self.game_over_msg = msg
        self.game_over_color = winner_color

    def set_openings(self, names: list):
        """设置检测到的开局名称"""
        self.opening_names = names

    def reset(self):
        """重置 UI 状态"""
        self.selected_piece = None
        self.legal_moves = []
        self.in_check = False
        self.game_over_msg = ""
        self.game_over_color = ""
        self.opening_names = []
        self.animating = False
        self.ai_thinking = False
        self.move_history_entries = []
        self.move_history_scroll = 0
