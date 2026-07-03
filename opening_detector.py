# opening_detector.py - 开局走法识别与语音触发
# 根据走法历史匹配中国象棋经典开局

class OpeningDetector:
    """开局识别器，根据走法历史检测经典开局"""

    def __init__(self):
        self.history = []          # [(color, piece_type, from_row, from_col, to_row, to_col), ...]
        self.triggered = set()     # 已触发的开局名称，防止重复播放
        # 定义开局检测规则
        self.rules = [
            OpeningRule("当头炮", self._check_central_cannon),
            OpeningRule("仙人指路", self._check_fairy_move),
            OpeningRule("飞象局", self._check_elephant_opening),
            OpeningRule("过宫炮", self._check_passing_cannon),
            OpeningRule("起马局", self._check_horse_opening),
        ]

    def add_move(self, color: str, piece_type: str,
                 from_row: int, from_col: int,
                 to_row: int, to_col: int) -> list:
        """
        添加一步走法记录，返回本次触发的开局名称列表。
        """
        self.history.append((color, piece_type, from_row, from_col, to_row, to_col))
        triggered = []
        for rule in self.rules:
            if rule.name not in self.triggered and rule.check_fn(self.history):
                self.triggered.add(rule.name)
                triggered.append(rule.name)
        return triggered

    def remove_last_move(self):
        """撤销最后一步（悔棋时同步撤销触发状态）"""
        if self.history:
            last = self.history.pop()
            # 重新计算触发状态（简化：清空触发，全部重新检测）
            self.triggered.clear()
            for rule in self.rules:
                if rule.check_fn(self.history):
                    self.triggered.add(rule.name)

    def reset(self):
        """重置开局检测器"""
        self.history.clear()
        self.triggered.clear()

    def get_triggered_names(self) -> list:
        """返回已触发的开局名称列表"""
        return list(self.triggered)

    # ============ 各开局检测函数 ============

    def _check_central_cannon(self, history):
        """
        当头炮：红第一步 炮二平五(炮从(7,1)→(7,4)) 或 炮八平五(炮从(7,7)→(7,4))
        即红炮走到中间列 col=4
        """
        if not history:
            return False
        first = history[0]
        color, ptype, fr, fc, tr, tc = first
        if color == "red" and ptype == "cannon" and tc == 4:
            # 从原始炮位出发：炮二(7,1)或炮八(7,7) → (7,4)
            if (fr, fc) in [(7, 1), (7, 7)] and tr == 7:
                return True
            # 也允许其他路线最终到 col=4
            if tc == 4:
                return True
        return False

    def _check_fairy_move(self, history):
        """
        仙人指路：红第一步 兵七进一，即红兵从 (6,6) 走到 (5,6)
        """
        if not history:
            return False
        first = history[0]
        color, ptype, fr, fc, tr, tc = first
        if color == "red" and ptype == "pawn" and fc == 6:
            return True
        return False

    def _check_elephant_opening(self, history):
        """
        飞象局：红第一步 相三进五(相从(9,2)→(7,4)) 或 相七进五(相从(9,6)→(7,4))
        """
        if not history:
            return False
        first = history[0]
        color, ptype, fr, fc, tr, tc = first
        if color == "red" and ptype == "elephant":
            # 初始位置 (9,2) 或 (9,6)，目标 (7,4)
            if (fr, fc) in [(9, 2), (9, 6)] and (tr, tc) == (7, 4):
                return True
        return False

    def _check_passing_cannon(self, history):
        """
        过宫炮：红第一步 炮二平六(炮从(7,1)→(7,3)) 或 炮八平四(炮从(7,7)→(7,5))
        """
        if not history:
            return False
        first = history[0]
        color, ptype, fr, fc, tr, tc = first
        if color == "red" and ptype == "cannon":
            # 炮二平六: (7,1)→(7,3)
            if (fr, fc) == (7, 1) and tr == 7 and tc == 3:
                return True
            # 炮八平四: (7,7)→(7,5)
            if (fr, fc) == (7, 7) and tr == 7 and tc == 5:
                return True
        return False

    def _check_horse_opening(self, history):
        """
        起马局：红第一步 马二进三(马从(9,1)→(7,2)) 或 马八进七(马从(9,7)→(7,6))
        """
        if not history:
            return False
        first = history[0]
        color, ptype, fr, fc, tr, tc = first
        if color == "red" and ptype == "knight":
            if (fr, fc) in [(9, 1), (9, 7)]:
                return True
        return False


class OpeningRule:
    """开局规则定义"""
    __slots__ = ("name", "check_fn")

    def __init__(self, name: str, check_fn):
        self.name = name
        self.check_fn = check_fn
