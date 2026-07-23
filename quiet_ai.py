import math
import random

def get_legal_puts(state):
    """現在の盤面で打てるすべての手（r, c, a）のリストを返す"""
    puts = []
    for r in range(state.size + 1):
        for c in range(state.size + 1):
            for a in range(2):
                if a == 0 and c == state.size:
                    continue
                if a == 1 and r == state.size:
                    continue

                # まだ引かれていない線なら合法手として追加
                if not state.field[r][c][a]:
                    puts.append((r, c, a))

    return puts

def is_madaokeru(state):
    """
    盤面に安全手が残っているなら，True.
    """
    for r in range(state.size):
        for c in range(state.size):
            # すでに獲得済みの箱はスキップ 一応．
            if state.boxes[r][c] != -1:
                continue

            # 周囲4辺の引かれている線の数をカウント
            lines = 0
            if state.field[r][c][0]: lines += 1      # 上
            if state.field[r + 1][c][0]: lines += 1  # 下
            if state.field[r][c][1]: lines += 1      # 左
            if state.field[r][c + 1][1]: lines += 1  # 右

            if lines < 2:
                return True
    return False

def is_quiet_state(state):
    """
    盤面が『静止状態（誰も箱を取れない）』かどうかを判定する。
    「あと1本で完成する箱（周囲に3本線が引かれた未獲得の箱）」が1つもなければ True を返す。
    """
    for r in range(state.size):
        for c in range(state.size):
            # すでに獲得済みの箱はスキップ
            if state.boxes[r][c] != -1:
                continue

            # 周囲4辺の引かれている線の数をカウント
            lines = 0
            if state.field[r][c][0]: lines += 1      # 上
            if state.field[r + 1][c][0]: lines += 1  # 下
            if state.field[r][c][1]: lines += 1      # 左
            if state.field[r][c + 1][1]: lines += 1  # 右

            # 3本線が引かれている箱がある＝次の手で箱を取れるため非静止
            if lines == 3:
                return False

    return True


def evaluate(state, ai_player):
    """評価関数（AIのスコア - 相手のスコア）"""
    ai_score = 0
    opponent_score = 0

    for r in range(state.size):
        for c in range(state.size):
            owner = state.boxes[r][c]
            if owner == ai_player:
                ai_score += 1
            elif owner != -1:
                opponent_score += 1

    return ai_score - opponent_score


def minimax(state, depth, ai_player, qdepth=1):
    """
    静止探索付きミニマックス探索
    - depth: 通常探索の残り深さ（0で通常探索終了）
    - qdepth: 静止探索の最大延長深さ（通常探索終了後に消費）
    """
    legal_puts = get_legal_puts(state)

    # 1. ゲーム終了条件（打てる手がない）
    if not legal_puts:
        return evaluate(state, ai_player)

    # 2. 探索打ち切り判定
    if depth <= 0:
        #print(f"qdepth: {qdepth}")
        # 盤面が静止している、または静止探索の限界(qdepth==0)に達した場合は評価値を返す
        if is_quiet_state(state) or qdepth <= 0 or is_madaokeru(state):
            return evaluate(state, ai_player)

    # 次の探索用に深さパラメータを更新
    # depth が残っていれば depth を減らし、depth==0 以降は qdepth を減らす
    next_depth = depth - 1 if depth > 0 else 0
    next_qdepth = qdepth - 1 if depth <= 0 else qdepth

    # Maxノード：AIの手番（評価値を最大化）
    if state.player == ai_player:
        max_eval = -math.inf
        for put in legal_puts:
            next_state = state.put(*put)
            if next_state is None:
                continue

            # State.put 内で手番交代（連続ターン）が処理されるため、そのまま再帰呼び出し
            eval_val = minimax(next_state, next_depth, ai_player, next_qdepth)
            max_eval = max(max_eval, eval_val)
        return max_eval

    # Minノード：相手の手番（評価値を最小化）
    else:
        min_eval = math.inf
        for put in legal_puts:
            next_state = state.put(*put)
            if next_state is None:
                continue

            eval_val = minimax(next_state, next_depth, ai_player, next_qdepth)
            min_eval = min(min_eval, eval_val)
        return min_eval


def search_best_put(state, depth, ai_player, max_qdepth=3):
    """ミニマックス（＋静止探索）を用いて最適な手を選ぶ関数"""
    legal_puts = get_legal_puts(state)

    if not legal_puts:
        return None  # 打てる手がない場合

    # 同点時の選択肢をランダム化するためシャッフル
    random.shuffle(legal_puts)

    best_put = None
    best_value = -math.inf

    for put in legal_puts:
        next_state = state.put(*put)
        if next_state is None:
            continue

        # 最初の1手を打った後の状態から探索を開始（depth - 1）
        put_value = minimax(next_state, depth - 1, ai_player, qdepth=max_qdepth)

        if put_value > best_value:
            best_value = put_value
            best_put = put

    return best_put