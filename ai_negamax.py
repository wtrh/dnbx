import math
import random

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

def negamax(state, depth):
    """NegaMaxの計算(再帰関数)"""
    legal_puts = get_legal_puts(state)

    if depth == 0 or not legal_puts:
        return state.evaluate()

    max_eval = -math.inf
    for put in legal_puts:
        next_state = state.put(*put)
        if next_state is None:
            continue

        # 【超重要】手番が変わったかどうかのチェック
        if next_state.player != state.player:
            # 手番交代：相手視点になるので評価値を反転(-)させる
            eval_val = -negamax(next_state, depth - 1)
        else:
            # 連続着手：手番が同じままなので反転させない
            eval_val = negamax(next_state, depth - 1)

        max_eval = max(max_eval, eval_val)

    return max_eval

def search_best_put(state, depth, ai_player):
    """NegaMaxを用いて最適な手を選ぶ関数 (ai_player引数不要！)"""
    legal_puts = get_legal_puts(state)
    if not legal_puts:
        return None

    random.shuffle(legal_puts)
    best_put = None
    best_value = -math.inf

    for put in legal_puts:
        next_state = state.put(*put)
        if next_state is None:
            continue

        if next_state.player != state.player:
            put_value = -negamax_macro(next_state, depth - 1)
        else:
            put_value = negamax_macro(next_state, depth - 1)

        if put_value > best_value:
            best_value = put_value
            best_put = put

    return best_put


# ---
# マクロムーブを組み合わせるパターン

def get_macro_states(state):
    """
    盤面を解析し、到達可能な「次の盤面状態(State)のリスト」を返す。
    即取りできるチェーンがある場合は、それを全取り / ダブルクロスした盤面に一足飛びする。
    """
    capturables = state.find_all_capturable_boxes()

    # 1. 即取り可能なマスがない場合 -> 通常の1手を打った盤面リストを返す
    if not capturables:
        next_states = []
        for put in get_legal_puts(state):
            ns = state.put(*put)
            if ns:
                next_states.append(ns)
        return next_states

    # 2. 即取り可能なマスがある場合 -> 1つのチェーンをたどる
    start_r, start_c = capturables[0]
    chain_moves = state.trace_one_chain(start_r, start_c)
    chain_length = len(chain_moves)

    # 確実に打てる手がない場合(イレギュラー)のガード
    if chain_length == 0:
        return []

    # === 【マクロムーブ分岐処理】 ===
    if chain_length <= 2:
        # 長さ1〜2なら「全取り」のみを強制
        state_take_all = state
        for move in chain_moves:
            state_take_all = state_take_all.put(*move)
            
        # まだ別のチェーン(他の即取りマス)があるなら、再帰的に続けて取る
        return get_macro_states(state_take_all)

    else:
        # 長さ3以上なら「全取り」と「ダブルクロス」の2択を生成
        results = []

        # 選択肢A: 全取り (Take All)
        state_take_all = state
        for move in chain_moves:
            state_take_all = state_take_all.put(*move)
        
        # 全取りした結果、他の別のチェーンがあるならそれも選択肢の先で展開
        next_after_take_all = get_macro_states(state_take_all)
        if next_after_take_all:
            results.extend(next_after_take_all)
        else:
            results.append(state_take_all)

        # 選択肢B: ダブルクロス (Double-Cross)
        state_dc = state.generate_double_cross_state(chain_moves)
        results.append(state_dc)

        return results

def negamax_macro(state, depth):
    next_states = get_macro_states(state)

    if depth == 0 or not next_states:
        return state.evaluate()

    max_eval = -math.inf
    for next_state in next_states:
        # マクロムーブでは「ダブルクロスした時」や「すべてのチェーンが終了した時」に
        # 手番が交代するため、判定ロジックは先ほどとまったく同じ！
        if next_state.player != state.player:
            eval_val = -negamax_macro(next_state, depth - 1)
        else:
            eval_val = negamax_macro(next_state, depth - 1)

        max_eval = max(max_eval, eval_val)

    return max_eval
