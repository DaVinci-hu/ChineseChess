# main.py - 中国象棋 GUI 游戏入口
# 整合所有模块，实现游戏主循环、事件处理和状态机
# 支持双人对战 / 人机对战两种模式

import sys
import os
import ctypes
import time
import pygame
from pygame.locals import QUIT, MOUSEBUTTONDOWN, MOUSEMOTION, VIDEORESIZE, MOUSEWHEEL

# 抑制 SDL 窗口最大化行为
os.environ['SDL_VIDEO_CENTERED'] = '1'

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(__file__))

from constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT,
    COLOR_BG,
    INITIAL_LAYOUT, BOARD_POSITIONS,
    GameState,
)
from board import Board
from pieces import Piece, create_initial_pieces, find_piece_at, get_king
from game_logic import (
    get_legal_moves, apply_move,
    is_king_under_attack, is_checkmate_or_stalemate,
    MoveRecord, clone_board,
)
from sound_manager import SoundManager
from opening_detector import OpeningDetector
from ui import UIManager
import ai


class ChineseChessGame:
    """中国象棋游戏主类"""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("中国象棋")

        # 设计分辨率（虚拟画布尺寸，所有布局基于此）
        self.design_w = WINDOW_WIDTH
        self.design_h = WINDOW_HEIGHT

        # 实际窗口（可缩放），强制非最大化
        self.window_w = self.design_w
        self.window_h = self.design_h
        self.screen = pygame.display.set_mode(
            (self.design_w, self.design_h), pygame.RESIZABLE
        )
        self._restore_window()

        # 虚拟画布：所有游戏内容绘制在此 surface 上，然后等比缩放输出
        self.virtual_screen = pygame.Surface((self.design_w, self.design_h))

        # 缩放与 letterbox 参数
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0

        self.clock = pygame.time.Clock()
        self.running = True

        # 子系统
        self.board = Board()
        self.ui = UIManager()
        self.sound = SoundManager()
        self.opening_detector = OpeningDetector()

        # 游戏数据
        self.pieces = create_initial_pieces(INITIAL_LAYOUT)
        self.move_history = []

        # 游戏模式
        self.game_mode = "pvp"      # "pvp" 双人对战 / "pve" 人机对战
        self.ai_color = "black"     # AI 执黑（人类执红先手）
        self.ai_depth = 3           # AI 搜索深度

        # 状态机
        self.state = GameState.WAITING_SELECT
        self.current_turn = "red"

        # 同步 UI 模式
        self.ui.game_mode = self.game_mode

        # 播放对局开始音效
        self.sound.play("opening")

    # ============================================================
    #  坐标转换：实际窗口像素 → 虚拟画布像素
    # ============================================================

    def _window_to_virtual(self, wx: float, wy: float) -> tuple:
        """将实际窗口坐标转换为虚拟画布坐标"""
        vx = (wx - self.offset_x) / self.scale
        vy = (wy - self.offset_y) / self.scale
        return (vx, vy)

    def _restore_window(self):
        """强制恢复窗口为正常状态（非最大化）"""
        try:
            hwnd = pygame.display.get_wm_info()['window']
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
        except Exception:
            pass

    # ============================================================
    #  更新缩放参数（窗口大小变化时调用）
    # ============================================================

    def _update_scale(self):
        """根据当前窗口尺寸计算等比缩放参数"""
        rw = self.window_w / self.design_w
        rh = self.window_h / self.design_h
        self.scale = min(rw, rh)  # 取较小比例，保证内容完整显示

        sw = int(self.design_w * self.scale)
        sh = int(self.design_h * self.scale)
        self.offset_x = (self.window_w - sw) // 2
        self.offset_y = (self.window_h - sh) // 2

    # ============================================================
    #  主循环
    # ============================================================

    def run(self):
        """游戏主循环"""
        self._update_scale()
        while self.running:
            self.clock.tick(60)
            current_time = pygame.time.get_ticks() / 1000.0

            self._handle_events()

            if self.state == GameState.ANIMATING:
                still_animating = self.ui.update_animation(current_time)
                if not still_animating:
                    self._on_animation_complete()

            elif self.state == GameState.AI_THINKING:
                self._do_ai_move()

            self._render()

        pygame.quit()
        sys.exit()

    # ============================================================
    #  事件处理
    # ============================================================

    def _handle_events(self):
        """处理所有 pygame 事件"""
        for event in pygame.event.get():
            if event.type == QUIT:
                self.running = False

            elif event.type == VIDEORESIZE:
                # 窗口大小变化，更新实际尺寸和缩放参数
                self.window_w = event.w
                self.window_h = event.h
                self.screen = pygame.display.set_mode(
                    (self.window_w, self.window_h), pygame.RESIZABLE
                )
                self._update_scale()

            elif event.type == MOUSEMOTION:
                # 转换鼠标坐标为虚拟画布坐标
                vx, vy = self._window_to_virtual(event.pos[0], event.pos[1])
                self.ui.update_mouse((vx, vy))

            elif event.type == MOUSEBUTTONDOWN and event.button == 1:
                vx, vy = self._window_to_virtual(event.pos[0], event.pos[1])
                self._on_mouse_click((vx, vy))

            elif event.type == MOUSEWHEEL:
                # 鼠标滚轮：走法历史滚动
                mx, my = pygame.mouse.get_pos()
                vx, vy = self._window_to_virtual(mx, my)
                self.ui.handle_scroll((vx, vy), event.y)

    def _on_mouse_click(self, pos: tuple):
        """处理鼠标左键点击（pos 已是虚拟坐标）"""
        if self.state == GameState.ANIMATING:
            return

        if self.state == GameState.GAME_OVER:
            btn = self.ui.check_button_click(pos)
            if btn == "restart":
                self._restart_game()
            elif btn == "mode":
                self._toggle_game_mode()
            return

        btn = self.ui.check_button_click(pos)
        if btn == "undo":
            self._undo_move()
            return
        if btn == "restart":
            self._restart_game()
            return
        if btn == "mode":
            self._toggle_game_mode()
            return

        # AI 思考中不允许人类操作
        if self.state == GameState.AI_THINKING:
            return

        # 人机模式下 AI 回合不允许人类操作
        if self.game_mode == "pve" and self.current_turn == self.ai_color:
            return

        # 棋盘点击（使用虚拟坐标）
        board_coord = UIManager.pixel_to_board(pos[0], pos[1])
        if board_coord is None:
            if self.state == GameState.PIECE_SELECTED:
                self._clear_selection()
            return

        row, col = board_coord
        self._handle_board_click(row, col)

    # ============================================================
    #  棋盘交互
    # ============================================================

    def _handle_board_click(self, row: int, col: int):
        if self.state == GameState.WAITING_SELECT:
            self._try_select_piece(row, col)
        elif self.state == GameState.PIECE_SELECTED:
            self._try_move_piece(row, col)

    def _try_select_piece(self, row: int, col: int):
        piece = find_piece_at(self.pieces, row, col)
        if piece is None or piece.color != self.current_turn:
            return
        piece.set_lift(-20)
        legal_moves = get_legal_moves(self.pieces, piece)
        self.ui.set_state(
            selected_piece=piece,
            legal_moves=legal_moves,
            current_turn=self.current_turn,
            in_check=is_king_under_attack(self.pieces, self.current_turn),
        )
        self.state = GameState.PIECE_SELECTED

    def _try_move_piece(self, row: int, col: int):
        piece = self.ui.selected_piece
        clicked_piece = find_piece_at(self.pieces, row, col)
        if clicked_piece and clicked_piece.color == self.current_turn:
            piece.set_lift(0)
            legal_moves = get_legal_moves(self.pieces, clicked_piece)
            clicked_piece.set_lift(-20)
            self.ui.set_state(
                selected_piece=clicked_piece,
                legal_moves=legal_moves,
                current_turn=self.current_turn,
                in_check=is_king_under_attack(self.pieces, self.current_turn),
            )
            return

        legal_target = None
        for r, c, is_cap in self.ui.legal_moves:
            if r == row and c == col:
                legal_target = (r, c, is_cap)
                break

        if legal_target is None:
            self._clear_selection()
            return

        _, _, is_capture = legal_target
        from_row, from_col = piece.row, piece.col
        from_pos = BOARD_POSITIONS[from_row][from_col]
        to_pos = BOARD_POSITIONS[row][col]
        captured = find_piece_at(self.pieces, row, col)
        piece.set_lift(0)

        self.ui.start_move_animation(piece, from_pos, to_pos, captured_piece=captured)
        self.state = GameState.ANIMATING
        self._pending_move = {
            "piece": piece,
            "from_row": from_row,
            "from_col": from_col,
            "to_row": row,
            "to_col": col,
            "captured": captured,
            "is_capture": is_capture,
        }

    # ============================================================
    #  动画完成回调
    # ============================================================

    def _on_animation_complete(self):
        info = self._pending_move
        piece = info["piece"]
        from_row, from_col = info["from_row"], info["from_col"]
        to_row, to_col = info["to_row"], info["to_col"]
        captured = info["captured"]
        is_capture = info["is_capture"]

        apply_move(self.pieces, piece, to_row, to_col)

        record = MoveRecord(piece, from_row, from_col, to_row, to_col, captured)
        self.move_history.append(record)

        # 添加走法到历史列表
        desc = UIManager.move_to_chinese(piece, from_row, from_col, to_row, to_col)
        self.ui.add_move_to_history(desc, piece.color)

        old_turn = self.current_turn
        self.current_turn = "black" if old_turn == "red" else "red"

        triggered = self.opening_detector.add_move(
            piece.color, piece.piece_type, from_row, from_col, to_row, to_col
        )
        if triggered:
            for name in triggered:
                self.sound.play_opening(name)
                print(f"[开局检测] {name}")
            self.ui.set_openings(self.opening_detector.get_triggered_names())

        in_check = is_king_under_attack(self.pieces, self.current_turn)
        checkmate, stalemate, _ = is_checkmate_or_stalemate(self.pieces, self.current_turn)

        if checkmate:
            winner = "红方" if old_turn == "red" else "黑方"
            self.sound.play("win")
            self.ui.set_game_over(f"{winner} 获胜！（将死）", old_turn)
            self.state = GameState.GAME_OVER
            self.ui.set_state(selected_piece=None, legal_moves=[], current_turn=self.current_turn, in_check=in_check)
            self.ui.ai_thinking = False
            self._pending_move = None
            return
        elif stalemate:
            winner = "红方" if old_turn == "red" else "黑方"
            self.sound.play("win")
            self.ui.set_game_over(f"{winner} 获胜！（困毙）", old_turn)
            self.state = GameState.GAME_OVER
            self.ui.set_state(selected_piece=None, legal_moves=[], current_turn=self.current_turn, in_check=in_check)
            self.ui.ai_thinking = False
            self._pending_move = None
            return

        # 游戏未结束：将军优先，只放 check；否则放吃子或普通移动音效
        if in_check:
            self.sound.play("check")
        elif is_capture:
            self.sound.play("capture")
        else:
            self.sound.play("move")

        self.ui.set_state(selected_piece=None, legal_moves=[], current_turn=self.current_turn, in_check=in_check)
        self._pending_move = None

        # 人机模式：轮到 AI 则进入思考状态
        if self.game_mode == "pve" and self.current_turn == self.ai_color:
            self.state = GameState.AI_THINKING
            self.ui.ai_thinking = True
            self._ai_move_start_time = time.time()
        else:
            self.state = GameState.WAITING_SELECT

    def _clear_selection(self):
        if self.ui.selected_piece:
            self.ui.selected_piece.set_lift(0)
        self.ui.set_state(
            selected_piece=None, legal_moves=[],
            current_turn=self.current_turn,
            in_check=is_king_under_attack(self.pieces, self.current_turn),
        )
        self.state = GameState.WAITING_SELECT

    # ============================================================
    #  悔棋
    # ============================================================

    def _undo_move(self):
        if not self.move_history:
            return
        self._clear_selection()

        steps_to_undo = min(2, len(self.move_history))
        for _ in range(steps_to_undo):
            if not self.move_history:
                break
            record = self.move_history.pop()
            piece = find_piece_at(self.pieces, record.to_row, record.to_col)
            if piece is None:
                continue
            piece.move_to(record.from_row, record.from_col)
            if record.captured_piece_type:
                for p in self.pieces:
                    if (not p.is_alive and p.piece_type == record.captured_piece_type
                            and p.color == record.captured_piece_color
                            and p.row == record.to_row and p.col == record.to_col):
                        p.is_alive = True
                        p.move_to(record.to_row, record.to_col)
                        break

        self.opening_detector.remove_last_move()
        if steps_to_undo == 2:
            self.opening_detector.remove_last_move()

        if steps_to_undo % 2 == 1:
            self.current_turn = "black" if self.current_turn == "red" else "red"

        # 同步更新 UI 走法历史
        self.ui.pop_move_from_history()
        if steps_to_undo == 2:
            self.ui.pop_move_from_history()

        self.ui.set_openings(self.opening_detector.get_triggered_names())
        self.ui.set_state(
            current_turn=self.current_turn,
            in_check=is_king_under_attack(self.pieces, self.current_turn),
        )
        self.ui.ai_thinking = False
        self.state = GameState.WAITING_SELECT

    # ============================================================
    #  重新开始
    # ============================================================

    def _restart_game(self):
        self.pieces = create_initial_pieces(INITIAL_LAYOUT)
        self.move_history.clear()
        self.opening_detector.reset()
        self.current_turn = "red"
        self.state = GameState.WAITING_SELECT
        self.ui.reset()
        self.ui.current_turn = "red"
        self.ui.game_mode = self.game_mode

        # 播放对局开始音效
        self.sound.play("opening")

    # ============================================================
    #  游戏模式切换
    # ============================================================

    def _toggle_game_mode(self):
        """切换双人对战 / 人机对战模式"""
        self.game_mode = "pve" if self.game_mode == "pvp" else "pvp"
        self.ui.game_mode = self.game_mode
        self._restart_game()

    # ============================================================
    #  AI 走棋
    # ============================================================

    def _do_ai_move(self):
        """AI 思考并执行走棋"""
        best = ai.get_best_move(self.pieces, self.ai_color, self.ai_depth)
        if best is None:
            # AI 无合法走法，应已被将死或困毙（由 _on_animation_complete 判定）
            self.ui.ai_thinking = False
            self.state = GameState.WAITING_SELECT
            return

        piece, to_row, to_col = best
        from_row, from_col = piece.row, piece.col
        captured = find_piece_at(self.pieces, to_row, to_col)
        is_capture = captured is not None
        from_pos = BOARD_POSITIONS[from_row][from_col]
        to_pos = BOARD_POSITIONS[to_row][to_col]

        self.ui.start_move_animation(piece, from_pos, to_pos, captured_piece=captured)
        self.state = GameState.ANIMATING
        self.ui.ai_thinking = False
        self._pending_move = {
            "piece": piece,
            "from_row": from_row,
            "from_col": from_col,
            "to_row": to_row,
            "to_col": to_col,
            "captured": captured,
            "is_capture": is_capture,
        }

    # ============================================================
    #  渲染（虚拟画布 → 等比缩放 → 实际屏幕）
    # ============================================================

    def _render(self):
        # 1. 绘制所有内容到虚拟画布
        self.virtual_screen.fill(COLOR_BG)
        self.board.draw(self.virtual_screen)
        self.ui.draw_move_hints(self.virtual_screen)
        self.ui.draw_pieces(self.virtual_screen, self.pieces)
        self.ui.draw_panel(self.virtual_screen)
        if self.state == GameState.GAME_OVER:
            self.ui.draw_game_over_overlay(self.virtual_screen)

        # 2. 等比缩放到实际窗口
        sw = int(self.design_w * self.scale)
        sh = int(self.design_h * self.scale)
        if sw > 0 and sh > 0 and (sw, sh) != (self.design_w, self.design_h):
            scaled = pygame.transform.smoothscale(self.virtual_screen, (sw, sh))
        else:
            scaled = self.virtual_screen

        # 3. letterbox：居中输出，两侧/上下填黑
        self.screen.fill((0, 0, 0))
        self.screen.blit(scaled, (self.offset_x, self.offset_y))
        pygame.display.flip()


# ============================================================
#  入口
# ============================================================

if __name__ == "__main__":
    game = ChineseChessGame()
    game.run()
