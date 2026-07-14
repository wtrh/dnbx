import time
from state import State
from ai import search_best_put

def run_benchmark():
    # ===========================================
    # 計測する条件を設定
    # ===========================================
    BOARD_SIZE = 5  # 盤面のサイズ
    AI_DEPTH = 3    # AIが何手先まで読むか
    AI_PLAYER = 1   # AIのプレイヤー番号

    print("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    print("┃ ⏱️ AI処理スピード ベンチマークテスト ┃")
    print("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")
    print(f"盤面サイズ : {BOARD_SIZE} × {BOARD_SIZE}")
    print(f"探索の深さ : {AI_DEPTH} 手先")
    print("-" * 40)

    # 初期盤面を作成
    state = State(BOARD_SIZE)

    print("計測スタート...")

    start_time = time.perf_counter()

    # AIの最善手を探索
    best_put = search_best_put(state, depth=AI_DEPTH, ai_player=AI_PLAYER)

    # 計測終了
    end_time = time.perf_counter()

    # かかった時間を計算（終了時間　- 開始時間)
    elapsed_time  = end_time - start_time

    print("\n✅ 思考完了！")
    print(f"選ばれた手 : {best_put}")
    print(f"処理時間   : {elapsed_time:.4f} 秒")
    print("-" * 40)

if __name__ == "__main__":
    run_benchmark()


