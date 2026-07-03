
import random
from game_logic import (
    get_all_legal_moves_for_color, clone_board, apply_move,
    is_king_under_attack, is_checkmate_or_stalemate,
)
from pieces import find_piece_at


# ============================================================
#  棋子基础价值
# ============================================================

PIECE_VALUES = {
    "king":    10000,
    "rook":     900,
    "cannon":   450,
    "knight":   400,
    "elephant": 200,
    "advisor":  200,
    "pawn":     100,
}

# 兵过河后价值翻倍
PAWN_CROSSED_BONUS = 100


# ============================================================
#  位置价值表 (Piece-Square Table)
#  红方视角：row 9 为底线，row 0 为对方底线
#  黑方视角：镜像翻转
# ============================================================

# 車：鼓励占中路和对方阵地
ROOK_PST = [
    [14, 14, 12, 18, 16, 18, 12, 14, 14],
    [16, 20, 18, 24, 26, 24, 18, 20, 16],
    [12, 12, 12, 18, 18, 18, 12, 12, 12],
    [12, 18, 16, 22, 22, 22, 16, 18, 12],
    [12, 14, 12, 18, 18, 18, 12, 14, 12],
    [12, 16, 14, 20, 20, 20, 14, 16, 12],
    [ 6, 10,  8, 14, 14, 14,  8, 10,  6],
    [ 4,  8,  6, 14, 12, 14,  6,  8,  4],
    [ 8,  4,  8, 16,  8, 16,  8,  4,  8],
    [-2, 10,  6, 14, 12, 14,  6, 10, -2],
]

# 馬：鼓励跳向中心
KNIGHT_PST = [
    [ 4,  8, 16, 12,  4, 12, 16,  8,  4],
    [ 4, 10, 28, 16,  8, 16, 28, 10,  4],
    [12, 14, 16, 20, 18, 20, 16, 14, 12],
    [ 8, 24, 18, 24, 20, 24, 18, 24,  8],
    [ 6, 16, 14, 18, 16, 18, 14, 16,  6],
    [ 4, 12, 16, 14, 12, 14, 16, 12,  4],
    [ 2,  6,  8,  6, 10,  6,  8,  6,  2],
    [ 4,  2,  8,  8,  4,  8,  8,  2,  4],
    [ 0,  2,  4,  4, -2,  4,  4,  2,  0],
    [ 0, -4,  0,  0,  0,  0,  0, -4,  0],
]

# 炮：鼓励中路架炮
CANNON_PST = [
    [ 6,  4,  0,-10,-12,-10,  0,  4,  6],
    [ 2,  2,  0, -4,-14, -4,  0,  2,  2],
    [ 2,  2,  0,-10, -8,-10,  0,  2,  2],
    [ 0,  0, -2,  4, 10,  4, -2,  0,  0],
    [ 0,  0,  0,  2,  8,  2,  0,  0,  0],
    [-2,  0,  4,  2,  6,  2,  4,  0, -2],
    [ 0,  0,  0,  2,  4,  2,  0,  0,  0],
    [ 4,  0,  8,  6, 10,  6,  8,  0,  4],
    [ 0,  2,  4,  6,  6,  6,  4,  2,  0],
    [ 0,  0,  2,  6,  6,  6,  2,  0,  0],
]

# 兵：鼓励过河和逼近对方底线
PAWN_PST = [
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [10, 20, 30, 40, 50, 40, 30, 20, 10],
    [ 6, 12, 18, 30, 36, 30, 18, 12,  6],
    [ 4,  8, 16, 22, 28, 22, 16,  8,  4],
    [ 2,  4,  8, 12, 16, 12,  8,  4,  2],
    [ 0,  2,  4,  8,  8,  8,  4,  2,  0],
    [ 0,  0,  2,  4,  4,  4,  2,  0,  0],
    [ 0,  0, -2,  0,  0,  0, -2,  0,  0],
]

# 士：鼓励保护将
ADVISOR_PST = [
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0, 20,  0, 20,  0,  0,  0],
    [ 0,  0,  0,  0, 22,  0,  0,  0,  0],
    [ 0,  0,  0, 20,  0, 20,  0,  0,  0],
]

# 象：鼓励保护阵地
ELEPHANT_PST = [
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0, 20,  0,  0,  0, 20,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [18,  0,  0,  0, 23,  0,  0,  0, 18],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0, 20,  0,  0,  0, 20,  0,  0],
]

POS_TABLES = {
    "rook":     ROOK_PST,
    "knight":   KNIGHT_PST,
    "cannon":   CANNON_PST,
    "pawn":     PAWN_PST,
    "advisor":  ADVISOR_PST,
    "elephant": ELEPHANT_PST,
    "king":     None,
}


# ============================================================
#  棋盘估值
# ============================================================

def evaluate_board(pieces):
    """
    评估棋盘局面，返回红方优势分值（正=红优，负=黑优）。
    """
    score = 0
    for p in pieces:
        if not p.is_alive:
            continue
        value = PIECE_VALUES.get(p.piece_type, 0)
        pos_bonus = 0
        pst = POS_TABLES.get(p.piece_type)
        if pst:
            r = p.row if p.color == "red" else (9 - p.row)
            pos_bonus = pst[r][p.col]
        # 兵过河加分
        if p.piece_type == "pawn":
            if p.color == "red" and p.row <= 4:
                value += PAWN_CROSSED_BONUS
            elif p.color == "black" and p.row >= 5:
                value += PAWN_CROSSED_BONUS

        sign = 1 if p.color == "red" else -1
        score += sign * (value + pos_bonus)

    return score


# ============================================================
#  排序走法（吃子优先，提高剪枝效率）
# ============================================================

def _score_move(piece, move):
    """给走法评分，吃子走法高分，用于走法排序"""
    _, _, is_capture = move
    if is_capture:
        captured_value = PIECE_VALUES.get(piece.piece_type, 0) * 0.1
        return PIECE_VALUES.get("rook", 900) + captured_value
    return 0


# ============================================================
#  Minimax + Alpha-Beta 剪枝
# ============================================================

def minimax(pieces, depth, alpha, beta, is_maximizing, color):
    """
    Alpha-Beta 剪枝搜索。
    is_maximizing: 当前是否是红方（最大化分值）的回合
    color: 当前走棋方
    返回 (score, best_move) 其中 best_move 为 (piece, to_row, to_col)
    """
    if depth == 0:
        return evaluate_board(pieces), None

    all_moves = get_all_legal_moves_for_color(pieces, color)
    if not all_moves:
        checkmate, stalemate, in_check = is_checkmate_or_stalemate(pieces, color)
        if checkmate:
            return (-99999 if is_maximizing else 99999), None
        return 0, None

    # 收集所有走法并排序
    move_list = []
    for piece, moves in all_moves.items():
        for mv in moves:
            move_list.append((piece, mv, _score_move(piece, mv)))
    move_list.sort(key=lambda x: x[2], reverse=True)

    best_move = None

    if is_maximizing:
        max_eval = -999999
        for piece, mv, _ in move_list:
            to_row, to_col, _ = mv
            sim_pieces = clone_board(pieces)
            sim_piece = find_piece_at(sim_pieces, piece.row, piece.col)
            if sim_piece is None:
                continue
            apply_move(sim_pieces, sim_piece, to_row, to_col)
            eval_score, _ = minimax(
                sim_pieces, depth - 1, alpha, beta,
                False, "black" if color == "red" else "red"
            )
            if eval_score > max_eval:
                max_eval = eval_score
                best_move = (piece, to_row, to_col)
            alpha = max(alpha, eval_score)
            if beta <= alpha:
                break
        return max_eval, best_move
    else:
        min_eval = 999999
        for piece, mv, _ in move_list:
            to_row, to_col, _ = mv
            sim_pieces = clone_board(pieces)
            sim_piece = find_piece_at(sim_pieces, piece.row, piece.col)
            if sim_piece is None:
                continue
            apply_move(sim_pieces, sim_piece, to_row, to_col)
            eval_score, _ = minimax(
                sim_pieces, depth - 1, alpha, beta,
                True, "black" if color == "red" else "red"
            )
            if eval_score < min_eval:
                min_eval = eval_score
                best_move = (piece, to_row, to_col)
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
        return min_eval, best_move


# ============================================================
#  对外接口
# ============================================================

def get_best_move(pieces, color, depth=3):
    """
    AI 入口：获取指定颜色的最佳走法。
    返回 (piece, to_row, to_col) 或 None。
    """
    all_moves = get_all_legal_moves_for_color(pieces, color)
    if not all_moves:
        return None

    is_max = (color == "red")
    score, move = minimax(pieces, depth, -999999, 999999, is_max, color)
    return move
