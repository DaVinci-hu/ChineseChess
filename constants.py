# constants.py - 中国象棋游戏常量定义
# 包含颜色、尺寸、坐标、棋子初始布局等所有常量

# ==================== 设计分辨率（虚拟画布） ====================
DESIGN_WIDTH = 1020
DESIGN_HEIGHT = 1000

# ==================== 棋盘参数 ====================
WINDOW_WIDTH = 1020
WINDOW_HEIGHT = 860
BOARD_WIDTH = 800
BOARD_HEIGHT = 900
BOARD_MARGIN_LEFT = 80   # 棋盘左边距
BOARD_MARGIN_TOP = 70    # 棋盘上边距

ROWS = 10  # 0~9 行（红方底线 row=9，黑方底线 row=0）
COLS = 9   # 0~8 列（col=0 为最左）

CELL_SIZE = 80  # 交叉点间距（像素）

PANEL_X = BOARD_WIDTH + 10  # 右侧面板起始 X
PANEL_WIDTH = WINDOW_WIDTH - PANEL_X - 10

# ==================== 颜色定义 ====================
COLOR_BG = (210, 180, 140)           # 主背景
COLOR_BOARD_BG = (205, 170, 125)     # 棋盘底色（木纹基调）
COLOR_BOARD_LINE = (60, 40, 20)      # 棋盘线色
COLOR_PANEL_BG = (220, 200, 160)     # 面板背景
COLOR_PANEL_BORDER = (140, 100, 60)

COLOR_RED_PIECE_BG = (180, 40, 40)   # 红方棋子底色
COLOR_RED_PIECE_TEXT = (255, 215, 0) # 红方文字色（金）
COLOR_RED_HIGHLIGHT = (255, 100, 100)
COLOR_RED_SHADOW = (100, 20, 20)

COLOR_BLACK_PIECE_BG = (30, 55, 30)  # 黑方棋子底色
COLOR_BLACK_PIECE_TEXT = (210, 210, 210)  # 黑方文字色（银灰）
COLOR_BLACK_HIGHLIGHT = (80, 130, 80)
COLOR_BLACK_SHADOW = (15, 25, 15)

COLOR_SELECTED_RING = (255, 255, 0)  # 选中棋子光环
COLOR_MOVE_HINT = (0, 200, 0, 120)   # 可移动提示（半透明绿）
COLOR_CAPTURE_HINT = (255, 50, 50, 160)  # 可吃子提示（半透明红）

COLOR_TEXT_NORMAL = (50, 30, 10)
COLOR_TEXT_TITLE = (40, 20, 0)
COLOR_BUTTON_BG = (160, 120, 70)
COLOR_BUTTON_HOVER = (190, 150, 90)
COLOR_BUTTON_TEXT = (255, 255, 240)

COLOR_CHECK_WARNING = (255, 60, 60)  # 将军告警色

# ==================== 棋子参数 ====================
PIECE_RADIUS = 35       # 棋子半径
PIECE_LIFT_Y = 20       # 选中悬空偏移
PIECE_SHADOW_OFFSET = 5

# ==================== 棋子字符映射 ====================
# 红方棋子名
RED_PIECES = {
    "king":    "帅",
    "advisor": "仕",
    "elephant":"相",
    "knight":  "馬",
    "rook":    "車",
    "cannon":  "炮",
    "pawn":    "兵",
}
# 黑方棋子名
BLACK_PIECES = {
    "king":    "将",
    "advisor": "士",
    "elephant":"象",
    "knight":  "馬",
    "rook":    "車",
    "cannon":  "砲",
    "pawn":    "卒",
}

# ==================== 初始布局 ====================
# 棋盘坐标：board[row][col]，row 从上到下 0~9，col 从左到右 0~8
# 红方（红色，位于下方 row=6~9）
# 黑方（黑色，位于上方 row=0~3）

INITIAL_LAYOUT = [
    # (row, col, piece_type, color)，color: "red" / "black"
    # 黑方底线 row=0
    (0, 0, "rook",    "black"),
    (0, 1, "knight",  "black"),
    (0, 2, "elephant","black"),
    (0, 3, "advisor", "black"),
    (0, 4, "king",    "black"),
    (0, 5, "advisor", "black"),
    (0, 6, "elephant","black"),
    (0, 7, "knight",  "black"),
    (0, 8, "rook",    "black"),
    # 黑方炮位 row=2
    (2, 1, "cannon", "black"),
    (2, 7, "cannon", "black"),
    # 黑方兵 row=3
    (3, 0, "pawn", "black"),
    (3, 2, "pawn", "black"),
    (3, 4, "pawn", "black"),
    (3, 6, "pawn", "black"),
    (3, 8, "pawn", "black"),

    # 红方兵 row=6
    (6, 0, "pawn", "red"),
    (6, 2, "pawn", "red"),
    (6, 4, "pawn", "red"),
    (6, 6, "pawn", "red"),
    (6, 8, "pawn", "red"),
    # 红方炮位 row=7
    (7, 1, "cannon", "red"),
    (7, 7, "cannon", "red"),
    # 红方底线 row=9
    (9, 0, "rook",    "red"),
    (9, 1, "knight",  "red"),
    (9, 2, "elephant","red"),
    (9, 3, "advisor", "red"),
    (9, 4, "king",    "red"),
    (9, 5, "advisor", "red"),
    (9, 6, "elephant","red"),
    (9, 7, "knight",  "red"),
    (9, 8, "rook",    "red"),
]

# ==================== 动画参数 ====================
ANIM_DURATION_MOVE = 0.2    # 移动动画时长（秒）
ANIM_DURATION_CAPTURE = 0.15  # 吃子消失动画时长
ANIM_FPS = 60

# ==================== 游戏状态 ====================
class GameState:
    WAITING_SELECT = 0   # 等待选子
    PIECE_SELECTED = 1   # 已选子，待走子
    ANIMATING = 2        # 动画中
    GAME_OVER = 3        # 游戏结束
    AI_THINKING = 4      # AI 思考中

# ==================== 棋盘位置矩阵 ====================
def build_board_positions():
    """预计算棋盘所有交叉点的像素坐标，返回 board_positions[row][col] = (px, py)"""
    positions = []
    for row in range(ROWS):
        row_list = []
        for col in range(COLS):
            x = BOARD_MARGIN_LEFT + col * CELL_SIZE
            y = BOARD_MARGIN_TOP + row * CELL_SIZE
            row_list.append((x, y))
        positions.append(row_list)
    return positions

BOARD_POSITIONS = build_board_positions()

# ==================== 九宫范围 ====================
# 红方九宫: row 7~9, col 3~5
# 黑方九宫: row 0~2, col 3~5
RED_PALACE_ROWS = range(7, 10)
RED_PALACE_COLS = range(3, 6)
BLACK_PALACE_ROWS = range(0, 3)
BLACK_PALACE_COLS = range(3, 6)

def in_palace(row, col, color):
    """判断坐标是否在己方九宫内"""
    if color == "red":
        return row in RED_PALACE_ROWS and col in RED_PALACE_COLS
    else:
        return row in BLACK_PALACE_ROWS and col in BLACK_PALACE_COLS

def has_passed_river(row, color):
    """判断棋子是否已过河（兵/卒专用）"""
    if color == "red":
        return row <= 4  # 红方过河意味着 row <= 4
    else:
        return row >= 5  # 黑方过河意味着 row >= 5
