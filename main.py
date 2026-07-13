from state import State
from ai import search_best_put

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

def main():
    # 盤面のサイズ（最初は2×2がおすすめ。広げるとAIの思考が長くなります）
    BOARD_SIZE = 3
    state = State(BOARD_SIZE)
    max_boxes = BOARD_SIZE * BOARD_SIZE
    
    # プレイヤーの設定
    HUMAN_PLAYER = 0
    AI_PLAYER = 1
    AI_DEPTH = 3  # AIが何手先まで読むか（数値を上げると強いが遅い）
    
    print("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    print("┃  ドットアンドボックスへようこそ！  ┃")
    print("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")
    print("あなた: プレイヤー0  |  AI: プレイヤー1")
    print("入力形式: 行 列 方向 (スペース区切り)")
    print("例: '0 0 0' -> 座標(0,0)から右(水平)に線を引く")
    print("例: '0 1 1' -> 座標(0,1)から下(垂直)に線を引く")
    print("※ 終了する場合は 'q' を入力\n")
    
    while True:
        print_board(state)
        
        # 終了判定
        filled_boxes = sum(1 for row in state.boxes for box in row if box != -1)
        if filled_boxes == max_boxes:
            print("🎉 ゲーム終了 🎉")
            score0 = sum(1 for row in state.boxes for box in row if box == 0)
            score1 = sum(1 for row in state.boxes for box in row if box == 1)
            print(f"結果 -> プレイヤー0(あなた): {score0}点 | プレイヤー1(AI): {score1}点")
            
            if score0 > score1:
                print(">> あなたの勝利です！おめでとうございます！")
            elif score1 > score0:
                print(">> AIの勝利です！")
            else:
                print(">> 引き分け！")
            break
            
        # ==========================================
        # 人間のターン (プレイヤー0)
        # ==========================================
        if state.player == HUMAN_PLAYER:
            user_input = input(f"[あなた] 線を入力 (r c a): ")
            
            if user_input.lower() == 'q':
                print("ゲームを中断しました。")
                break
                
            try:
                r, c, a = map(int, user_input.split())
                
                # 範囲外の数値を弾く簡易チェック
                if not (0 <= r <= BOARD_SIZE and 0 <= c <= BOARD_SIZE and a in (0, 1)):
                    print("⚠️ エラー: 座標または方向が範囲外です。")
                    continue
                
                next_state = state.put(r, c, a)
                if next_state is None:
                    print("⚠️ エラー: そこには線を引けません！（盤面外かすでに引かれています）")
                    continue
                
                # 問題なければ状態を更新
                state = next_state
                
            except ValueError:
                print("⚠️ エラー: 「0 0 0」のように3つの数字をスペースで区切って入力してください。")
                
        # ==========================================
        # AIのターン (プレイヤー1)
        # ==========================================
        elif state.player == AI_PLAYER:
            print("🤖 AIが思考中...")
            
            # AIに最適な手を計算させる
            best_put = search_best_put(state, depth=AI_DEPTH, ai_player=AI_PLAYER)
            
            if best_put:
                r, c, a = best_put
                direction = "水平(右)" if a == 0 else "垂直(下)"
                print(f">> AIは ({r}, {c}) の {direction}線 を引きました！")
                
                # AIの手を適用
                state = state.put(r, c, a)
            else:
                print("エラー: AIが打てる手を見つけられませんでした。")
                break

if __name__ == "__main__":
    main()


