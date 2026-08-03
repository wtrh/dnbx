
from state import State

class StateChain(State):
    def clone(self):
        """deepcopyの代わりに、Stateのコピーを作成するメソッド"""
        new_state = StateChain(self.size)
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

    def count_capturable_boxes(self):
        capturable_boxes = 0
        for r in range(self.size):
            for c in range(self.size):
                doors = self.get_undrawn_doors(r, c)
                if len(doors) == 0:
                    capturable_boxes += 1
        return capturable_boxes

    def evaluate(self, ai_player):
        """
        静的評価関数（ai_player 視点）
        正の値: ai_player が有利 / 負の値: 相手が有利
        """
        # ==========================================
        # Step 1: 確定済みスコア差 (ai_player 視点)
        # ==========================================
        score_diff = self.get_score_diff(ai_player)

        # ==========================================
        # Step 2: チェーンとループの検出＆分類
        # ==========================================
        all_chains, all_loops = self.find_all_chains_and_loops()

        long_chains = [length for length in all_chains if length >= 3]
        long_loops = [length for length in all_loops if length >= 4]

        C = len(long_chains)
        L = len(long_loops)

        # ロングチェーン・ループがない場合は確定スコア差のみ
        if C == 0 and L == 0:
            return float(score_diff)

        # ==========================================
        # Step 3: チェーン期待値 (ChainContribution)
        # ==========================================
        total_chain_boxes = sum(long_chains) + sum(long_loops)

        # ダブルクロス等による犠牲コストの計算: Penalty = 8L + 4(C - 1)
        if C > 0:
            penalty = 8 * L + 4 * (C - 1)
        else:
            penalty = max(0, 8 * L - 4)

        chain_contribution = total_chain_boxes - penalty

        # ==========================================
        # Step 4: パリティ判定（どちらが支配権を握るか）
        # ==========================================
        safe_moves = self.count_safe_moves()
        total_long_structures = C + L

        # 「現在の盤面の手番プレイヤー (self.player)」が支配権を握るか？
        current_turn_controls = ((safe_moves + total_long_structures) % 2 == 1)

        # 「ai_player」が支配権を握るか？へ変換
        if self.player == ai_player:
            ai_controls = current_turn_controls
        else:
            ai_controls = not current_turn_controls

        # ==========================================
        # Step 5: 最終評価値の合算 (ai_player 視点)
        # ==========================================
        control_bonus_weight = 2.8

        if ai_controls:
            # AIがラストチェーンを支配できる場合（プラス評価）
            total_eval = score_diff + chain_contribution + control_bonus_weight
        else:
            # 相手がラストチェーンを支配する場合（マイナス評価）
            total_eval = score_diff - chain_contribution - control_bonus_weight

        # 盤面にある「3本辺マス（即取れるマス）」を数える
        capturable_count = self.count_capturable_boxes() # 3本辺マスの数を取得する関数

        #if capturable_count > 0:
            # 3本辺のマスは、いま手番を持っているプレイヤー(self.player)が必ず取れる！
        #    if self.player == ai_player:
        #        return float(score_diff + capturable_count + 10.0)  # AIが得する
        #    else:
        #        return float(score_diff - capturable_count - 10.0)  # 相手が得する（自殺手のペナルティ）
        return float(total_eval)
