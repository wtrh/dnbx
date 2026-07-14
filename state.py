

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
        
    def clone(self):
        """deepcopyの代わりに、Stateのコピーを作成するメソッド"""
        new_state = State(self.size)
        new_state.player = self.player

        new_state.boxes = [row[:] for row in self.boxes]

        new_state.field = [[[v for v in a] for a in c] for c in self.field]

        return new_state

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

        new_state = self.clone()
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