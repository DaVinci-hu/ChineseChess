# pieces.py - 棋子类定义
# 每个棋子对象存储其类型、颜色、棋盘位置和显示属性

from constants import (
    RED_PIECES, BLACK_PIECES,
    BOARD_POSITIONS, PIECE_RADIUS,
    COLOR_RED_PIECE_BG, COLOR_RED_PIECE_TEXT,
    COLOR_BLACK_PIECE_BG, COLOR_BLACK_PIECE_TEXT,
    COLOR_RED_HIGHLIGHT, COLOR_RED_SHADOW,
    COLOR_BLACK_HIGHLIGHT, COLOR_BLACK_SHADOW,
)


class Piece:
    """中国象棋棋子"""

    __slots__ = ("piece_type", "color", "row", "col",
                 "display_char", "radius", "bg_color", "text_color",
                 "highlight_color", "shadow_color",
                 "is_alive", "draw_x", "draw_y", "lift_offset")

    def __init__(self, piece_type: str, color: str, row: int, col: int):
        """
        piece_type: "king"/"advisor"/"elephant"/"knight"/"rook"/"cannon"/"pawn"
        color: "red" / "black"
        row, col: 棋盘行列坐标
        """
        self.piece_type = piece_type
        self.color = color
        self.row = row
        self.col = col

        # 显示字符
        char_map = RED_PIECES if color == "red" else BLACK_PIECES
        self.display_char = char_map[piece_type]

        # 视觉效果参数
        self.radius = PIECE_RADIUS
        if color == "red":
            self.bg_color = COLOR_RED_PIECE_BG
            self.text_color = COLOR_RED_PIECE_TEXT
            self.highlight_color = COLOR_RED_HIGHLIGHT
            self.shadow_color = COLOR_RED_SHADOW
        else:
            self.bg_color = COLOR_BLACK_PIECE_BG
            self.text_color = COLOR_BLACK_PIECE_TEXT
            self.highlight_color = COLOR_BLACK_HIGHLIGHT
            self.shadow_color = COLOR_BLACK_SHADOW

        self.is_alive = True
        self.lift_offset = 0  # 选中悬空时的 y 偏移（负值表示上移）

        # 当前绘制坐标（像素），初始为棋盘坐标
        self._update_draw_pos()

    def _update_draw_pos(self):
        """根据棋盘坐标更新绘制像素坐标"""
        pos = BOARD_POSITIONS[self.row][self.col]
        self.draw_x = pos[0]
        self.draw_y = pos[1]

    def set_lift(self, offset: int):
        """设置悬空偏移量"""
        self.lift_offset = offset

    def move_to(self, row: int, col: int):
        """将棋子移动到新位置并更新绘制坐标"""
        self.row = row
        self.col = col
        self._update_draw_pos()

    def set_draw_pos(self, px: float, py: float):
        """直接设置绘制像素坐标（用于动画）"""
        self.draw_x = px
        self.draw_y = py

    def get_pixel_pos(self):
        """获取当前绘制像素坐标（含悬空偏移）"""
        return (self.draw_x, self.draw_y + self.lift_offset)

    def get_board_pixel_pos(self):
        """获取棋盘格点像素坐标（不含悬空偏移）"""
        pos = BOARD_POSITIONS[self.row][self.col]
        return (pos[0], pos[1])

    def clone(self):
        """深拷贝棋子（用于模拟走法）"""
        p = Piece(self.piece_type, self.color, self.row, self.col)
        p.is_alive = self.is_alive
        return p

    def __repr__(self):
        return f"Piece({self.color} {self.piece_type} at ({self.row},{self.col}))"


def create_initial_pieces(layout_data):
    """根据初始布局数据创建棋子列表"""
    pieces = []
    for row, col, ptype, color in layout_data:
        pieces.append(Piece(ptype, color, row, col))
    return pieces


def find_piece_at(pieces, row: int, col: int):
    """在棋子列表中查找位于指定坐标的存活棋子，无则返回 None"""
    for p in pieces:
        if p.is_alive and p.row == row and p.col == col:
            return p
    return None


def get_king(pieces, color: str):
    """获取指定颜色的帅/将"""
    for p in pieces:
        if p.is_alive and p.piece_type == "king" and p.color == color:
            return p
    return None
