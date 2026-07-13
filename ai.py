import math
import random
from state import State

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

def evaluate(state, ai_player):
    """評価関数"""
    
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


def minimax(state, depth, ai_player):
    """ミニマックスの計算(再帰関数)"""
    legal_puts = get_legal_puts(state)

    # 終了条件
    if depth == 0 or not legal_puts:
        return evaluate(state, ai_player)
    
    # Maxノード：AIの手番で、評価値を最大化
    if state.player == ai_player:
        max_eval = -math.inf
        for put in legal_puts:
            next_state = state.put(*put)
            # 念のための処理（なくてもいい）
            if next_state is None:
                continue

            # 再帰的に次の手番を探索
            eval = minimax(next_state, depth - 1, ai_player)
            max_eval = max(max_eval, eval)
        return max_eval
        
    # Minノード：相手の手番で、評価値を最小化
    else:
        min_eval = math.inf
        for put in legal_puts:
            next_state = state.put(*put)
            # 念のための処理（なくてもいい）
            if next_state is None:
                continue

            eval = minimax(next_state, depth - 1, ai_player)
            min_eval = min(min_eval, eval)
        return min_eval

    



def search_best_put(state, depth, ai_player):
    """ミニマックスを用いて最適な手を選ぶ関数"""
    legal_puts = get_legal_puts(state)

    if not legal_puts:
        return None  # 打てる手がない場合は None を返す
    
    # ワンパターンにならないように、シャッフル
    random.shuffle(legal_puts)

    best_put = None
    best_value = -math.inf

    for put in legal_puts:
        next_state = state.put(*put)
        # 念のための処理（なくてもいい）
        if next_state is None:
            continue

        # 次の深さから探索を開始
        put_value = minimax(next_state, depth - 1, ai_player)

        # これまで見つけた手よりも良ければ更新
        if put_value > best_value:
            best_value = put_value
            best_put = put

    return best_put







