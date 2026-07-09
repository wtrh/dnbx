import pprint
import copy
import unittest
import io
from contextlib import redirect_stdout

class State:
    def __init__(self, size):
        self.player = 0 # プレイヤーは 0 と 1
        self.size = size
        # 修正: 箱の初期値を -1 (未獲得) に変更
        self.boxes = [[-1] * size for _ in range(size)] 
        
        # 修正: r+1, c+1 の参照エラーを防ぐため、配列サイズを size + 1 に拡張
        self.field = [[[False for _ in range(2)] for _ in range(size + 1)] for _ in range(size + 1)]

    def change_player(self):
        if self.player == 0:
            return 1
        else:
            return 0

    def put(self, r, c, a):

        # ========== 無効な手のチェック ==========
        # 1. 右端からはみ出す線のチェック
        if a == 0 and c == self.size:
            return None
        # 2. 下端からはみ出す線のチェック
        if a == 1 and r == self.size:
            return None
        
        # 3. すでに線が引かれている場合のチェック
        if self.field[r][c][a]:
            return None
        # =======================================

        new_state = copy.deepcopy(self)
        change = True

        if a == 0:
            if r != 0:
                up_box = self.field[r - 1][c][0] and self.field[r - 1][c][1] and self.field[r - 1][c + 1][1]
                if up_box:
                    new_state.boxes[r - 1][c] = self.player
                    change = False
                    
            # 修正: 一番下の線(r == self.size)の場合は、それより下に箱は存在しない
            if r != self.size: 
                lower_box = self.field[r][c][1] and self.field[r][c + 1][1] and self.field[r + 1][c][0]
                if lower_box:
                    new_state.boxes[r][c] = self.player
                    change = False
            
        elif a == 1:
            if c != 0:
                left_box = self.field[r][c - 1][0] and self.field[r][c - 1][1] and self.field[r + 1][c - 1][0]
                if left_box:
                    new_state.boxes[r][c - 1] = self.player
                    change = False
                    
            # 修正: 一番右の線(c == self.size)の場合は、それより右に箱は存在しない
            if c != self.size: 
                rigth_box = self.field[r][c][0] and self.field[r + 1][c][0] and self.field[r][c + 1][1]
                if rigth_box:
                    new_state.boxes[r][c] = self.player
                    change = False

        new_state.field[r][c][a] = True

        if change:
            new_state.player = self.change_player()

        # 修正: 完成した新しいStateを返す
        return new_state
    
def print_board(state):
    """
    現在の State の盤面をターミナルに分かりやすく出力する関数
    """
    print(f"--- 現在の手番: プレイヤー {state.player} ---")
    
    for r in range(state.size + 1):
        # 1. 「点」と「水平線」を描画する行
        row_str = ""
        for c in range(state.size + 1):
            row_str += "o"  # 点
            
            # 右側に水平線が存在する可能性があるか
            if c < state.size:
                if state.field[r][c][0]:
                    row_str += "---"  # 引かれている
                else:
                    row_str += "   "  # 引かれていない
        print(row_str)

        # 2. 「垂直線」と「箱の所有者」を描画する行
        if r < state.size:
            col_str = ""
            for c in range(state.size + 1):
                # 下側に垂直線が引かれているか
                if state.field[r][c][1]:
                    col_str += "|"
                else:
                    col_str += " "
                
                # 箱の中身（所有者）
                if c < state.size:
                    owner = state.boxes[r][c]
                    if owner == 0:
                        col_str += " 0 "  # プレイヤー0の箱
                    elif owner == 1:
                        col_str += " 1 "  # プレイヤー1の箱
                    else:
                        col_str += "   "  # 誰のものでもない
            print(col_str)
    print("----------------------------\n")
    


# ※ ここに先ほどの State クラスと print_board 関数がある前提です

class TestPrintBoard(unittest.TestCase):

    def test_print_board_initial_state(self):
        """1. 初期状態の盤面が正しく出力されるかのテスト"""
        state = State(2)
        
        # 仮想の出力先（ファイルのようなもの）を用意
        f = io.StringIO()
        
        # print() の出力先を f に切り替えて実行
        with redirect_stdout(f):
            print_board(state)
        
        # キャプチャした文字列を取得
        output = f.getvalue()

        print("\n【テスト中の実際の盤面出力】")
        print(output)
        
        # 期待される出力（改行や空白の数も厳密に合わせます）
        expected_output = (
            "--- 現在の手番: プレイヤー 0 ---\n"
            "o   o   o\n"
            "         \n" # 垂直線も箱もない行
            "o   o   o\n"
            "         \n"
            "o   o   o\n"
            "----------------------------\n\n"
        )
        self.assertEqual(output, expected_output)

    def test_print_board_with_lines_and_box(self):
        """2. 線が引かれ、箱が獲得された状態が正しく出力されるかのテスト"""
        state = State(2)
        
        # テスト3と同じ手順で左上の箱(0,0)をプレイヤー1が獲得する状態を作る
        s1 = state.put(0, 0, 0) # P0

        f = io.StringIO()
        with redirect_stdout(f):
            print_board(s1)

        output = f.getvalue()

        print("\n【テスト中の実際の盤面出力】")
        print(output)

        s2 = s1.put(0, 0, 1)    # P1

        f = io.StringIO()
        with redirect_stdout(f):
            print_board(s2)

        output = f.getvalue()

        print("\n【テスト中の実際の盤面出力】")
        print(output)

        s3 = s2.put(0, 1, 1)    # P0

        f = io.StringIO()
        with redirect_stdout(f):
            print_board(s3)
            
        output = f.getvalue()

        print("\n【テスト中の実際の盤面出力】")
        print(output)

        s4 = s3.put(1, 0, 0)    # P1 (箱獲得、連続ターン)
        
        f = io.StringIO()
        with redirect_stdout(f):
            print_board(s4)
            
        output = f.getvalue()

        print("\n【テスト中の実際の盤面出力】")
        print(output)
        
        expected_output = (
            "--- 現在の手番: プレイヤー 1 ---\n"
            "o---o   o\n"
            "| 1 |    \n" # 左と右に垂直線、中央にプレイヤー1
            "o---o   o\n"
            "         \n"
            "o   o   o\n"
            "----------------------------\n\n"
        )
        self.assertEqual(output, expected_output)

if __name__ == '__main__':
    # スクリプト実行時にテストを走らせる
    unittest.main(argv=['first-arg-is-ignored'], exit=False)

    state = State(3)
    s1 = state.put(0, 3, 0)
    print_board(s1)