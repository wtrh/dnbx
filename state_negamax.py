

from state import State

class StateNegaMax(State):
    def clone(self):
        """deepcopyの代わりに、Stateのコピーを作成するメソッド"""
        new_state = StateNegaMax(self.size)
        new_state.player = self.player

        new_state.boxes = [row[:] for row in self.boxes]

        new_state.field = [[[v for v in a] for a in c] for c in self.field]

        return new_state

    def get_undrawn_doors(self, r, c):
        """ボックス (r, c) の未引辺の方向 [0(UP), 1(DOWN), 2(LEFT), 3(RIGHT)] を返す"""
        doors = []
        if not self.field[r][c][0]:     doors.append(0) # UP
        if not self.field[r+1][c][0]:   doors.append(1) # DOWN
        if not self.field[r][c][1]:     doors.append(2) # LEFT
        if not self.field[r][c+1][1]:   doors.append(3) # RIGHT
        return doors

    def is_open_space(self, r, c):
        """
        指定座標が広いスペース(または盤面外)か判定する。
        盤面外なら連鎖の心配がない安全地帯(True)とみなす。
        """
        # 1. 範囲外(盤面外)チェック
        if r < 0 or r >= self.size or c < 0 or c >= self.size:
            return True
        
        # 2. 盤面内の場合: 未引辺が3本以上(引かれた辺が0〜1本)なら広いスペース
        return len(self.get_undrawn_doors(r, c)) >= 3

    def get_neighbor(self, r, c, door_dir):
        """指定方向の隣接座標 (nr, nc) を返す（範囲外チェックは呼び出し側や is_open_space で行う）"""
        if door_dir == 0: return (r - 1, c) # UP
        if door_dir == 1: return (r + 1, c) # DOWN
        if door_dir == 2: return (r, c - 1) # LEFT
        if door_dir == 3: return (r, c + 1) # RIGHT
        raise ValueError("Invalid direction")

    def trace_chain(self, r, c, exit_dir, visited):
        """(r, c) から exit_dir の方向に線形チェーンを辿り、長さを返す"""
        length = 0
        curr_r, curr_c = r, c
        curr_dir = exit_dir

        # 移動方向から、隣接マスからみた進入ドアの向きへ反転するマップ
        INCOMING_DIR_MAP = {0: 1, 1: 0, 2: 3, 3: 2}

        while True:
            visited[curr_r][curr_c] = True
            length += 1

            # 1. 隣接マスの座標を計算
            nr, nc = self.get_neighbor(curr_r, curr_c, curr_dir)

            # 2. 移動先が「盤面外」または「広いスペース(0-1本)」なら探索終了
            if self.is_open_space(nr, nc):
                break

            # 3. 2本ボックスではない（すでに誰かが取り始めた3本ボックス等）、または訪問済みなら終了
            doors = self.get_undrawn_doors(nr, nc)
            if len(doors) != 2 or visited[nr][nc]:
                break

            # 4. 次の出口を決定（2本のドアのうち、入ってきたドアではない方を選ぶ）
            incoming_dir = INCOMING_DIR_MAP[curr_dir]
            next_dir = doors[0] if doors[1] == incoming_dir else doors[1]

            curr_r, curr_c = nr, nc
            curr_dir = next_dir

        return length

    def find_all_chains_and_loops(self):
        visited = [[False] * self.size for _ in range(self.size)]
        chains = []
        loops = []

        # ==========================================
        # フェーズ1: 端点から線形チェーンを検出
        # ==========================================
        for r in range(self.size):
            for c in range(self.size):
                if visited[r][c]:
                    continue

                doors = self.get_undrawn_doors(r, c)
                if len(doors) != 2:
                    continue

                # 2つのドアの先の座標
                nr0, nc0 = self.get_neighbor(r, c, doors[0])
                nr1, nc1 = self.get_neighbor(r, c, doors[1])

                # 座標のまま安全に is_open_space に渡せる
                open0 = self.is_open_space(nr0, nc0)
                open1 = self.is_open_space(nr1, nc1)

                if open0 and not open1:
                    chains.append(self.trace_chain(r, c, doors[1], visited))
                elif not open0 and open1:
                    chains.append(self.trace_chain(r, c, doors[0], visited))
                elif open0 and open1:
                    # 両端が広いスペースに接する長さ1の通路
                    chains.append(1)
                    visited[r][c] = True

        # ==========================================
        # フェーズ2: 残った未訪問の2本ボックスからループを検出
        # ==========================================
        for r in range(self.size):
            for c in range(self.size):
                if not visited[r][c] and len(self.get_undrawn_doors(r, c)) == 2:
                    doors = self.get_undrawn_doors(r, c)
                    loops.append(self.trace_chain(r, c, doors[0], visited))

        return chains, loops

# ---

    def get_score_diff(self, ai_player):
        """ai_player 視点での獲得ボックス数の差分を計算"""
        ai_score = 0
        opp_score = 0
        for r in range(self.size):
            for c in range(self.size):
                owner = self.boxes[r][c]
                if owner == ai_player:
                    ai_score += 1
                elif owner != -1:
                    opp_score += 1
        return ai_score - opp_score

    def count_safe_moves(self):
        """
        「辺を引いても相手にボックスを取られない安全な手」の数を概算する。
        辺の数が0本または1本であるボックスに関連する未引辺などが該当。
        """
        safe_moves = 0
        for r in range(self.size):
            for c in range(self.size):
                # 辺が0本のボックスの周りは自由に引ける安全な場所
                # (シンプル化のため、0-box・1-boxの数を安全手数の目安とする)
                doors = self.get_undrawn_doors(r, c)
                if len(doors) == 4:
                    safe_moves += 2  # 0本ボックス1つあたり約2手の自由度
                elif len(doors) == 3:
                    safe_moves += 1  # 1本ボックス1つあたり約1手の自由度
        return safe_moves

    def get_score_diff(self):
        """現在の手番プレイヤー(self.player)視点での獲得ボックス数の差分"""
        my_score = 0
        opp_score = 0
        for r in range(self.size):
            for c in range(self.size):
                owner = self.boxes[r][c]
                if owner == self.player:
                    my_score += 1
                elif owner != -1:
                    opp_score += 1
        return my_score - opp_score

    def evaluate(self):
        """
        現在の state.player にとってどれだけ有利か を返す。
        (正: 現在のプレイヤーが有利 / 負: 相手プレイヤーが有利)
        """
        score_diff = self.get_score_diff()
        all_chains, all_loops = self.find_all_chains_and_loops()

        long_chains = [length for length in all_chains if length >= 3]
        long_loops = [length for length in all_loops if length >= 4]
        C, L = len(long_chains), len(long_loops)

        if C == 0 and L == 0:
            return float(score_diff)

        total_chain_boxes = sum(long_chains) + sum(long_loops)
        penalty = 8 * L + 4 * (C - 1) if C > 0 else max(0, 8 * L - 4)
        chain_contribution = total_chain_boxes - penalty

        safe_moves = self.count_safe_moves()
        will_control = ((safe_moves + C + L) % 2 == 1)
        control_bonus_weight = 2.8

        if will_control:
            return float(score_diff + chain_contribution + control_bonus_weight)
        else:
            return float(score_diff - chain_contribution - control_bonus_weight)

# ---
# マクロムーブ関連

    def get_undrawn_edge_of_box(self, r, c):
        """
        ちょうど3本引かれたボックス(r, c)の「残りの未引辺 (er, ec, a)」を1つ返す。
        """
        edges = [
            (r, c, 0),          # 上
            (r + 1, c, 0),      # 下
            (r, c, 1),          # 左
            (r, c + 1, 1)       # 右
        ]
        for er, ec, a in edges:
            if not self.field[er][ec][a]:
                return (er, ec, a)
        return None

    def find_all_capturable_boxes(self):
        """盤面全体の3本辺ボックスの座標リストを返す"""
        capturables = []
        for r in range(self.size):
            for c in range(self.size):
                if self.boxes[r][c] == -1:
                    doors = self.get_undrawn_doors(r, c)
                    if len(doors) == 1:
                        capturables.append((r, c))
        return capturables

    def trace_one_chain(self, start_r, start_c):
        """
        開始座標から連続獲得できる1つのチェーンを順にたどり、
        「獲得するための着手リスト」を返す。
        """
        moves = []
        current_state = self # 非破壊的にコピー(または参照進め)をたどる
        
        while True:
            # 該当ボックスが今も3本辺になっているか確認
            doors = current_state.get_undrawn_doors(start_r, start_c)
            if len(doors) != 1:
                break
                
            edge = current_state.get_undrawn_edge_of_box(start_r, start_c)
            if not edge:
                break
                
            moves.append(edge)
            next_state = current_state.put(*edge)
            if next_state is None:
                break
                
            # 直前の着手で連鎖的に3本辺になった新たなボックスを探す
            # (連続手番なので player は変わらない前提)
            new_capturables = next_state.find_all_capturable_boxes()
            if not new_capturables:
                break
                
            start_r, start_c = new_capturables[0]
            current_state = next_state

        return moves

    def generate_double_cross_state(self, moves):
        """
        長さ3以上のチェーンの着手リストから、
        最後2マスを取り残して「相手に手番を譲るダブルクロスの盤面」を生成する。
        """
        # 1. 残り2マスになる直前(長さ - 2)まで通常通り取り進める
        state = self
        for edge in moves[:-2]:
            state = state.put(*edge)
            
        # 2. 残り2マスになっている状態の盤面から、
        #    その2マスの間にある「共有辺」とは別の辺を1本引いて相手に手番を渡す
        capturables = state.find_all_capturable_boxes()
        if len(capturables) != 2:
            # ループ構造などで2マス同時に開く場合などの安全フォールバック
            return state.put(*moves[-1])

        (r1, c1), (r2, c2) = capturables[0], capturables[1]

        # r1, c1 ボックスの未引辺(残り1本)が共有辺のはず
        # 共有辺以外の自由な未引辺がないかチェックし、あれば引かない(共有辺ではない辺を探す)
        # 簡易的かつ確実なダブルクロス実行法:
        # すでに辺が引かれておらず、かつマスを獲得「しない」合法手を探して打つ
        legal_puts = get_legal_puts(state)
        for put in legal_puts:
            next_state = state.put(*put)
            if next_state and next_state.player != state.player:
                # プレイヤーが交代する＝マスを取らずに両マスを3本辺のまま譲る手！
                return next_state

        # 見つからない場合は通常の最終手
        return state.put(*moves[-1])


def get_legal_puts(state):
    """現在の盤面で打てるすべての手（r, c, a）のリストを返す"""
    puts = []
    for r in range(state.size + 1):
        for c in range(state.size + 1):
            for a in range(2):
                if a == 0 and c ==state.size:
                    continue
                if a == 1 and r == state.size:
                    continue

                # まだ引かれていない線なら合法手として追加
                if not state.field[r][c][a]:
                    puts.append((r, c, a))

    return puts
