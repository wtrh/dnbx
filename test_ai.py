import unittest
from state import State
from ai import get_legal_puts, evaluate, search_best_put

class TestAI(unittest.TestCase):

    def test_get_legal_puts(self):
        """1. 初期状態で正しい数の合法手が返ってくるかのテスト"""
        state = State(2)
        # 2x2の盤面には、水平線6本、垂直線6本の合計12本の線があるはず
        legal_puts = get_legal_puts(state)
        self.assertEqual(len(legal_puts), 12)

    def test_evaluate(self):
        """2. 評価関数が正しくスコアを計算するかのテスト"""
        state = State(2)
        
        # 強制的に箱(0,0)をプレイヤー1のものにする
        state.boxes[0][0] = 1 
        
        # AI(プレイヤー1)視点なら、+1点になるはず
        score_for_p1 = evaluate(state, ai_player=1)
        self.assertEqual(score_for_p1, 1)
        
        # 人間(プレイヤー0)視点なら、-1点になるはず
        score_for_p0 = evaluate(state, ai_player=0)
        self.assertEqual(score_for_p0, -1)

    def test_ai_takes_obvious_box(self):
        """3. リーチの箱がある時、AIが確実に箱を取る手を打つかのテスト"""
        state = State(2)
        
        # 箱(0,0)の3辺を引いておく（あと下(1, 0, 0)を引けば完成する状態）
        s1 = state.put(0, 0, 0) # 上
        s2 = s1.put(0, 0, 1)    # 左
        s3 = s2.put(0, 1, 1)    # 右
        
        # 現在の手番はプレイヤー1 (AI)
        # 深さ1で探索させれば、確実に最後の1本 (1, 0, 0) を見つけるはず
        best_put = search_best_put(s3, depth=1, ai_player=1)
        
        # AIが選んだ手が (1, 0, 0) であることを確認
        self.assertEqual(best_put, (1, 0, 0))

if __name__ == '__main__':
    unittest.main()