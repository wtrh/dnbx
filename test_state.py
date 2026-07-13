import unittest
import io
from contextlib import redirect_stdout
from state import State
from main import print_board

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