import argparse
import asyncio
import json
import sys
import traceback
import uuid

import aiohttp

from ai_negamax import search_best_put
from server_adapter_negamax import ParityError, apply_move, check_parity, sync_state
from main import print_board


async def play_game(base_url, room_id, player_name):
    # UUIDの生成
    player_id = str(uuid.uuid4())
    print(f"[{player_name}] My Player ID is {player_id}")

    # WebSocket接続
    base_url = base_url.rstrip("/")
    ws_url = base_url.replace("http://", "ws://").replace("https://", "wss://")
    full_ws_url = f"{ws_url}/ws/game/{room_id}"
    print(f"[{player_name}] Connecting to {full_ws_url}...")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.ws_connect(full_ws_url) as ws:
                print(f"[{player_name}] Connected.")

                # join 送信
                join_msg = {
                    "action": "join",
                    "playerId": player_id,
                    "playerName": player_name,
                    "type": "ai",
                }
                await ws.send_json(join_msg)

                ai_state = None
                ai_player_index = -1
                public_player_id: str | None = None

                # メッセージ受信ループ
                async for message in ws:
                    if message.type != aiohttp.WSMsgType.TEXT:
                        continue
                    try:
                        data = json.loads(message.data)
                    except json.JSONDecodeError:
                        print(f"[{player_name}] Warning: Received non-JSON text message: {message.data!r}")
                        continue
                    event = data.get("event")

                    # サーバエラー
                    if event == "error":
                        print(f"[{player_name}] Server Error: {data.get('message')}")

                    # ゲーム参加受付完了
                    elif event == "joined":
                        public_player_id = data.get("publicPlayerId")
                        print(f"[{player_name}] Joined: Public player ID: {public_player_id}")

                    # ゲームオーバー
                    elif event == "game_over":
                        winner = data.get("winner")
                        if winner == public_player_id:
                            print(f"[{player_name}] Game Over: I won!")
                        elif winner is None:
                            print(f"[{player_name}] Game Over: Draw.")
                        else:
                            print(f"[{player_name}] Game Over: I lost. Winner is {winner}")
                        break

                    # ゲーム進行中
                    elif event == "game_update":
                        state_data = data.get("state", {})
                        players = state_data.get("players", [])

                        # 自分が player 配列のどのインデックスにいるか確認
                        if public_player_id is not None:
                            ai_player_index = next(
                                (i for i, p in enumerate(players) if p.get("id") == public_player_id),
                                -1,
                            )

                        if ai_player_index == -1:
                            print(f"[{player_name}] Error: Could not find my player_index. My PublicPlayerID is {public_player_id}")
                            print(f"[{player_name}] Debug: Players = {players}")
                            continue

                        # 状態更新および検証(パリティチェックと回復)
                        try:
                            if ai_state is None:
                                # 初回更新
                                ai_state = sync_state(state_data)
                                print(f"init sync: {type(ai_state).__name__}")
                                if ai_state is None:
                                    print(f"[{player_name}] Waiting for initial board state from server...")
                                    continue
                            else:
                                # プレイ中の更新
                                last_move_edge = state_data.get("lastMoveEdge")
                                if last_move_edge:
                                    # オペレータ適用
                                    ai_state = apply_move(ai_state, last_move_edge)
                                    print(f"apply move: {type(ai_state).__name__}")

                            # 状態の一致確認
                            check_parity(state_data, ai_state)
                            print(f"[{player_name}] State synchronized.")
                        except ParityError as e:
                            # パリティエラー発生時の復旧処理
                            # apply_move()もしくはcheck_parity()でエラーが発生する可能性がある
                            # 前者は不正なムーブ、後者はサーバとの状態不整合
                            print(f"[{player_name}] Parity Error: {e}")
                            print(f"[{player_name}] Restoring state from server...")
                            try:
                                ai_state = sync_state(state_data)
                            except ValueError as ve:
                                # 復旧時に不正な盤面に遭遇した場合
                                print(f"[{player_name}] Fatal Error: {ve}")
                                break
                            if ai_state is None:
                                # 盤面が空の場合
                                print(f"[{player_name}] Error: Failed to restore state.")
                                continue
                        except ValueError as ve:
                            # 非正方盤面など、AIがプレイ不可能な致命的エラーはここで捕捉して終了
                            print(f"[{player_name}] Fatal Error: {ve}")
                            break

                        # ルームが参加待ち状態の場合は待機
                        status = state_data.get("status")
                        if status == "waiting":
                            print(f"[{player_name}] Room is waiting for players to join...")
                            continue

                        # 手番の確認
                        current_turn_index = state_data.get("currentTurnIndex")
                        print_board(ai_state)
                        print(f"print board: {type(ai_state).__name__}")

                        # 自分のターン
                        if current_turn_index == ai_player_index:
                            print(f"[{player_name}] My turn. Searching for best move...")

                            # 最善手を探索
                            search_depth = 4  # AIによる探索深さ
                            print(f"search best put (before): {type(ai_state).__name__}")
                            best_put = await asyncio.to_thread(search_best_put, ai_state, search_depth, ai_player_index)

                            if best_put is None:
                                print(f"[{player_name}] Error: No moves found.")
                                continue

                            # 負荷低減のための待機
                            await asyncio.sleep(0.2)

                            # 最善手をサーバに送信
                            r, c, a = best_put
                            edge_type = "horizontal" if a == 0 else "vertical"
                            move_msg = {
                                "action": "make_move",
                                "edgeType": edge_type,
                                "row": r,
                                "col": c,
                            }
                            await ws.send_json(move_msg)
                            print(f"[{player_name}] Sent move: {edge_type} {r} {c}")

                        # 相手のターン
                        else:
                            print(f"[{player_name}] Waiting for opponent's move.")

    except Exception as e:
        print(f"[{player_name}] Connection closed or Error occurred: {e}")
        traceback.print_exc()


async def main():
    parser = argparse.ArgumentParser(description="Dots and Boxes AI Client (Chain Detect ver.)")
    parser.add_argument("--url", type=str, default="http://localhost:8080", help="Backend HTTP API base URL")
    parser.add_argument("--room", type=str, help="Room ID to join. If not provided, a new room will be created.")
    parser.add_argument("--name", type=str, default="AI_Bot", help="Name of the AI player")
    parser.add_argument("--width", type=int, default=5, help="Width of new room")
    parser.add_argument("--height", type=int, default=5, help="Height of new room")
    parser.add_argument("--max-players", type=int, default=2, help="Max players number in a new room (only 2 is supported by this client)")
    args = parser.parse_args()

    if args.max_players != 2:
        print("[System] Error: This AI client currently supports only 2 players (max-players must be 2).")
        sys.exit(1)

    if args.width <= 0 or args.height <= 0:
        print("[System] Error: Width and height must be positive integers.")
        sys.exit(1)

    if args.width != args.height:
        print("[System] Error: This client currently supports only square boards (width == height).")
        sys.exit(1)

    room_id = args.room
    if room_id is None:
        # Create new room
        print(f"[System] Creating new room via {args.url.rstrip('/')}/api/rooms ...")
        try:
            async with aiohttp.ClientSession() as session:
                payload = {"width": args.width, "height": args.height, "mode": "pvp", "maxPlayers": args.max_players}
                async with session.post(f"{args.url.rstrip('/')}/api/rooms", json=payload) as resp:
                    if resp.status == 200 or resp.status == 201:
                        data = await resp.json()
                        room_id = data.get("roomId")
                        if not room_id:
                            raise ValueError(f"Missing roomId in response: {data}")
                        print(f"[System] Created room: {room_id}")
                    else:
                        error_text = await resp.text()
                        print(f"[System] Error: Failed to create room. HTTP Status: {resp.status}")
                        print(f"[System] Response: {error_text}")
                        sys.exit(1)
        except Exception as e:
            print(f"[System] Error: Could not create room: {e}")
            sys.exit(1)
    else:
        print(f"[System] Joining room: {room_id}")

    await play_game(args.url, room_id, args.name)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[System] Exiting...")
