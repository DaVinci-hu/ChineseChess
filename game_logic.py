# game_logic.py - 中国象棋核心逻辑
# 合法走法生成、将军检测、胜负判断

from constants import (
    ROWS, COLS,
    RED_PALACE_ROWS, RED_PALACE_COLS,
    BLACK_PALACE_ROWS, BLACK_PALACE_COLS,
    in_palace, has_passed_river,
)
from pieces import Piece, find_piece_at, get_king


# ============================================================
#  辅助函数
# ============================================================

def is_within_board(row: int, col: int) -> bool:
    """判断坐标是否在棋盘范围内"""
    return 0 <= row < ROWS and 0 <= col < COLS


def clone_board(pieces: list) -> list:
    """复制棋盘状态（棋子列表）"""
    return [p.clone() for p in pieces if p.is_alive]


def apply_move(pieces: list, piece: Piece, to_row: int, to_col: int):
    """在原列表上执行移动（吃掉目标位置的棋子），返回被吃棋子或 None"""
    target = find_piece_at(pieces, to_row, to_col)
    if target:
        target.is_alive = False
    piece.move_to(to_row, to_col)
    return target


def is_king_under_attack(pieces: list, color: str) -> bool:
    """
    判断指定颜色的帅/将是否处于被攻击状态。
    遍历对方所有存活棋子，检查是否存在能走到己方将位置的走法（不计合法性过滤，只算原始可达）。
    """
    king = get_king(pieces, color)
    if not king:
        return True  # 没有将视为被攻击（实际上不应该出现）

    enemy_color = "black" if color == "red" else "red"
    for p in pieces:
        if not p.is_alive or p.color != enemy_color:
            continue
        # 获取该棋子的原始可达位置（不过滤送将）
        raw_moves = get_raw_moves(pieces, p)
        for (r, c, _) in raw_moves:
            if r == king.row and c == king.col:
                return True
    return False


def is_checkmate_or_stalemate(pieces: list, color: str) -> tuple:
    """
    判断指定颜色是否被将死或困毙。
    返回 (is_checkmate, is_stalemate, in_check)
    - 如果无合法走法 + 被将军 → 将死
    - 如果无合法走法 + 未被将军 → 困毙
    """
    in_check = is_king_under_attack(pieces, color)

    # 检查该方是否存在任何合法走法
    has_legal = False
    for p in pieces:
        if not p.is_alive or p.color != color:
            continue
        moves = get_legal_moves(pieces, p)
        if moves:
            has_legal = True
            break

    if has_legal:
        return (False, False, in_check)

    # 无合法走法
    if in_check:
        return (True, False, True)   # 将死
    else:
        return (False, True, False)  # 困毙


# ============================================================
#  原始走法生成（不检查送将，不考虑将军）
# ============================================================

def get_raw_moves(pieces: list, piece: Piece) -> list:
    """
    返回棋子所有原始可走位置（不检查是否导致己方被将）。
    返回列表每项 (row, col, is_capture)。
    """
    ptype = piece.piece_type
    if ptype == "king":
        return _king_raw_moves(pieces, piece)
    elif ptype == "advisor":
        return _advisor_raw_moves(pieces, piece)
    elif ptype == "elephant":
        return _elephant_raw_moves(pieces, piece)
    elif ptype == "knight":
        return _knight_raw_moves(pieces, piece)
    elif ptype == "rook":
        return _rook_raw_moves(pieces, piece)
    elif ptype == "cannon":
        return _cannon_raw_moves(pieces, piece)
    elif ptype == "pawn":
        return _pawn_raw_moves(pieces, piece)
    return []


def _sliding_moves(pieces, piece, directions, max_steps=None):
    """车/炮的直线滑动走法"""
    moves = []
    for dr, dc in directions:
        steps = 0
        r, c = piece.row + dr, piece.col + dc
        while is_within_board(r, c):
            steps += 1
            if max_steps and steps > max_steps:
                break
            target = find_piece_at(pieces, r, c)
            if target:
                if target.color != piece.color:
                    moves.append((r, c, True))
                break
            else:
                moves.append((r, c, False))
            r += dr
            c += dc
    return moves


def _king_raw_moves(pieces, piece):
    """帅/将：九宫内上下左右各一步"""
    moves = []
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    for dr, dc in directions:
        nr, nc = piece.row + dr, piece.col + dc
        if not is_within_board(nr, nc):
            continue
        if not in_palace(nr, nc, piece.color):
            continue
        target = find_piece_at(pieces, nr, nc)
        if target and target.color == piece.color:
            continue
        is_cap = target is not None and target.color != piece.color
        moves.append((nr, nc, is_cap))

    # 将帅对面规则：如果同一列且之间无棋子，可直接飞将吃对方的将
    enemy_color = "black" if piece.color == "red" else "red"
    enemy_king = get_king(pieces, enemy_color)
    if enemy_king and enemy_king.col == piece.col:
        # 检查之间有无棋子
        min_row = min(piece.row, enemy_king.row)
        max_row = max(piece.row, enemy_king.row)
        blocked = False
        for r in range(min_row + 1, max_row):
            if find_piece_at(pieces, r, piece.col):
                blocked = True
                break
        if not blocked:
            moves.append((enemy_king.row, enemy_king.col, True))

    return moves


def _advisor_raw_moves(pieces, piece):
    """士/仕：九宫内斜走一步"""
    moves = []
    directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    for dr, dc in directions:
        nr, nc = piece.row + dr, piece.col + dc
        if not is_within_board(nr, nc):
            continue
        if not in_palace(nr, nc, piece.color):
            continue
        target = find_piece_at(pieces, nr, nc)
        if target and target.color == piece.color:
            continue
        is_cap = target is not None and target.color != piece.color
        moves.append((nr, nc, is_cap))
    return moves


def _elephant_raw_moves(pieces, piece):
    """象/相：走"田"字，不能过河，注意塞象眼"""
    moves = []
    # 田字走法：先走 (dr, dc) 到象眼，再走 (dr, dc) 到目标
    directions = [(-2, -2), (-2, 2), (2, -2), (2, 2)]
    eye_offsets = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    for i, (dr, dc) in enumerate(directions):
        nr, nc = piece.row + dr, piece.col + dc
        if not is_within_board(nr, nc):
            continue
        # 不能过河
        if piece.color == "red" and nr < 5:
            continue
        if piece.color == "black" and nr > 4:
            continue
        # 检查象眼
        eye_r, eye_c = piece.row + eye_offsets[i][0], piece.col + eye_offsets[i][1]
        if find_piece_at(pieces, eye_r, eye_c):
            continue  # 塞象眼
        target = find_piece_at(pieces, nr, nc)
        if target and target.color == piece.color:
            continue
        is_cap = target is not None and target.color != piece.color
        moves.append((nr, nc, is_cap))
    return moves


def _knight_raw_moves(pieces, piece):
    """马：走"日"字，别马脚"""
    # 马脚位置和对应的目标偏移
    knight_moves = [
        # (马脚偏移 dr, dc, 目标偏移 dr, dc)
        (-1, 0, -2, -1), (-1, 0, -2, 1),  # 上方马脚
        (1, 0, 2, -1),   (1, 0, 2, 1),     # 下方马脚
        (0, -1, -1, -2), (0, -1, 1, -2),   # 左方马脚
        (0, 1, -1, 2),   (0, 1, 1, 2),     # 右方马脚
    ]
    moves = []
    for leg_dr, leg_dc, target_dr, target_dc in knight_moves:
        leg_r, leg_c = piece.row + leg_dr, piece.col + leg_dc
        nr, nc = piece.row + target_dr, piece.col + target_dc
        if not is_within_board(nr, nc):
            continue
        # 别马脚
        if find_piece_at(pieces, leg_r, leg_c):
            continue
        target = find_piece_at(pieces, nr, nc)
        if target and target.color == piece.color:
            continue
        is_cap = target is not None and target.color != piece.color
        moves.append((nr, nc, is_cap))
    return moves


def _rook_raw_moves(pieces, piece):
    """车：直线走任意步，不能越子"""
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    return _sliding_moves(pieces, piece, directions)


def _cannon_raw_moves(pieces, piece):
    """炮：移动同车；吃子时必须翻过一个炮架"""
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    moves = []
    for dr, dc in directions:
        r, c = piece.row + dr, piece.col + dc
        # 移动模式：直线无阻挡走到空格
        while is_within_board(r, c):
            target = find_piece_at(pieces, r, c)
            if target:
                break  # 遇到棋子，移动模式停止
            moves.append((r, c, False))
            r += dr
            c += dc
        # 吃子模式：跳过第一个棋子（炮架），找后面的第一个棋子
        if is_within_board(r, c) and find_piece_at(pieces, r, c):
            # 跳过这个炮架
            r += dr
            c += dc
            while is_within_board(r, c):
                target = find_piece_at(pieces, r, c)
                if target:
                    if target.color != piece.color:
                        moves.append((r, c, True))
                    break  # 遇到棋子就停（不论颜色）
                r += dr
                c += dc
    return moves


def _pawn_raw_moves(pieces, piece):
    """兵/卒：未过河只能前进；过河后可前进/左/右，不能后退"""
    moves = []
    direction = -1 if piece.color == "red" else 1  # 红方向上（row减小），黑方下（row增大）

    # 前进
    nr, nc = piece.row + direction, piece.col
    if is_within_board(nr, nc):
        target = find_piece_at(pieces, nr, nc)
        if not target or target.color != piece.color:
            is_cap = target is not None
            moves.append((nr, nc, is_cap))

    # 过河后可横移
    if has_passed_river(piece.row, piece.color):
        for dc in (-1, 1):
            nr, nc = piece.row, piece.col + dc
            if is_within_board(nr, nc):
                target = find_piece_at(pieces, nr, nc)
                if not target or target.color != piece.color:
                    is_cap = target is not None
                    moves.append((nr, nc, is_cap))
    return moves


# ============================================================
#  合法走法（过滤送将）
# ============================================================

def get_legal_moves(pieces: list, piece: Piece) -> list:
    """
    获取棋子的所有合法走法，返回 [(row, col, is_capture), ...]。
    在原始走法的基础上，模拟移动后过滤掉会导致己方被将军的走法。
    """
    raw_moves = get_raw_moves(pieces, piece)
    legal = []

    for to_row, to_col, is_capture in raw_moves:
        # 模拟移动
        sim_pieces = clone_board(pieces)
        # 在克隆板上找到对应棋子
        sim_piece = None
        for p in sim_pieces:
            if p.row == piece.row and p.col == piece.col and p.piece_type == piece.piece_type:
                sim_piece = p
                break
        if not sim_piece:
            continue

        # 执行移动
        apply_move(sim_pieces, sim_piece, to_row, to_col)

        # 判断己方将是否被攻击
        if not is_king_under_attack(sim_pieces, piece.color):
            legal.append((to_row, to_col, is_capture))

    return legal


# ============================================================
#  获取指定颜色的所有合法走法
# ============================================================

def get_all_legal_moves_for_color(pieces: list, color: str) -> dict:
    """
    获取指定颜色所有棋子的合法走法。
    返回 {piece: [(row, col, is_capture), ...], ...}
    """
    all_moves = {}
    for p in pieces:
        if not p.is_alive or p.color != color:
            continue
        moves = get_legal_moves(pieces, p)
        if moves:
            all_moves[p] = moves
    return all_moves


# ============================================================
#  走法记录结构
# ============================================================

class MoveRecord:
    """一条走法记录，用于悔棋"""
    __slots__ = ("piece_type", "color", "from_row", "from_col",
                 "to_row", "to_col", "captured_piece_type",
                 "captured_piece_color")

    def __init__(self, piece, from_row, from_col, to_row, to_col,
                 captured=None):
        self.piece_type = piece.piece_type
        self.color = piece.color
        self.from_row = from_row
        self.from_col = from_col
        self.to_row = to_row
        self.to_col = to_col
        self.captured_piece_type = captured.piece_type if captured else None
        self.captured_piece_color = captured.color if captured else None

    def __repr__(self):
        return (f"{self.color} {self.piece_type} "
                f"({self.from_row},{self.from_col})→({self.to_row},{self.to_col})")
