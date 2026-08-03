# サーバコミュニケーション用アダプタ
# サーバから送られてきたlastMoveEdgeを基に、AI側の状態を更新
# サーバの状態とAIの状態を比較して、矛盾があればエラーとする

from state_negamax import StateNegaMax


class ParityError(Exception):
    pass


def check_parity(server_state: dict, ai_state: StateNegaMax):
    """
    サーバから受信した `state: dict` と、AI 側の `state: StateNegaMax` の一致を検証する。
    不一致の場合は ParityError、盤面の形状が不正な場合は ValueError を送出する。
    """

    players = server_state.get("players", [])
    try:
        player_id_to_index = {p["id"]: i for i, p in enumerate(players)}
    except (TypeError, KeyError) as e:
        raise ParityError(f"Invalid players payload from server: {players}") from e
    server_h_edges = server_state.get("horizontalEdges", [])
    server_v_edges = server_state.get("verticalEdges", [])
    server_boxes = server_state.get("boxes", [])

    size = ai_state.size

    # 形状の厳密な検証 (形状が崩れている場合はサーバ側ロジックが破綻しているとみなす)
    if not isinstance(server_h_edges, list) or len(server_h_edges) != size + 1 or any(not isinstance(row, list) or len(row) != size for row in server_h_edges):
        raise ValueError(f"Parity check failed: horizontalEdges has invalid shape, expected {size+1}x{size}.")

    if not isinstance(server_v_edges, list) or len(server_v_edges) != size or any(not isinstance(row, list) or len(row) != size + 1 for row in server_v_edges):
        raise ValueError(f"Parity check failed: verticalEdges has invalid shape, expected {size}x{size+1}.")

    if not isinstance(server_boxes, list) or len(server_boxes) != size or any(not isinstance(row, list) or len(row) != size for row in server_boxes):
        raise ValueError(f"Parity check failed: boxes has invalid shape, expected {size}x{size}.")

    for r in range(size + 1):
        for c in range(size):
            # 水平エッジのチェック
            s_edge = server_h_edges[r][c]
            a_edge = ai_state.field[r][c][0]

            if s_edge != a_edge:
                raise ParityError(f"Horizontal edge mismatch at ({r}, {c}): Server={s_edge}, AI={a_edge}")
    for r in range(size):
        for c in range(size + 1):
            # 垂直エッジのチェック
            s_edge = server_v_edges[r][c]
            a_edge = ai_state.field[r][c][1]

            if s_edge != a_edge:
                raise ParityError(f"Vertical edge mismatch at ({r}, {c}): Server={s_edge}, AI={a_edge}")
    for r in range(size):
        for c in range(size):
            # Boxのチェック
            s_box_owner_id = server_boxes[r][c]
            a_box_idx = ai_state.boxes[r][c]
            s_box_idx = player_id_to_index.get(s_box_owner_id, -1) if s_box_owner_id is not None else -1

            if s_box_idx != a_box_idx:
                raise ParityError(f"Box mismatch at ({r}, {c}): Server={s_box_idx}, AI={a_box_idx}")

    # Check current turn
    current_turn_index = server_state.get("currentTurnIndex", 0)
    if current_turn_index != ai_state.player:
        raise ParityError(f"Turn mismatch: Server={current_turn_index}, AI={ai_state.player}")


def apply_move(ai_state: StateNegaMax, last_move_edge: dict) -> StateNegaMax:
    """
    サーバから送られてきた lastMoveEdge を用いてAI側の状態を更新する
    """
    if not last_move_edge:
        return ai_state

    try:
        r = last_move_edge["row"]
        c = last_move_edge["col"]
        edge_type = last_move_edge["type"]
    except KeyError as e:
        raise ParityError(f"Missing key in lastMoveEdge: {e}") from e

    if not isinstance(r, int) or not isinstance(c, int):
        raise ParityError(f"Invalid row or col type in lastMoveEdge: row={r}, col={c}")

    size = ai_state.size
    if not (0 <= r <= size and 0 <= c <= size):
        raise ParityError(f"Move out of bounds from server: row={r}, col={c}, size={size}")

    if edge_type == "horizontal":
        a = 0
        if c == size:
            raise ParityError(f"Move out of bounds from server: ({r}, {c}, {edge_type}).")
    elif edge_type == "vertical":
        a = 1
        if r == size:
            raise ParityError(f"Move out of bounds from server: ({r}, {c}, {edge_type}).")
    else:
        raise ParityError(f"Invalid edge type in lastMoveEdge: {edge_type}")

    try:
        new_state = ai_state.put(r, c, a)
    except IndexError as e:
        raise ParityError(f"Move out of bounds from server: ({r}, {c}, {edge_type}).") from e

    if new_state is None:
        raise ParityError(
            f"Illegal/duplicate move from server: ({r}, {c}, {edge_type}). AI state cannot be updated."
        )
    return new_state


def sync_state(server_state: dict) -> StateNegaMax | None:
    """
    サーバからのフルステート情報を用いて、新しくAI側のStateを構築する
    パリティエラー復旧時に使用する
    途中参加時にも使用可能
    """
    server_h_edges = server_state.get("horizontalEdges", [])
    if not isinstance(server_h_edges, list) or not server_h_edges:
        return None

    if any(not isinstance(row, list) for row in server_h_edges) or not server_h_edges[0]:
        raise ValueError(
            "State synchronization failed: horizontalEdges has invalid shape; expected non-empty list of lists."
        )

    height = len(server_h_edges) - 1
    width = len(server_h_edges[0])
    if width != height:
        raise ValueError(f"Non-square board detected ({width}x{height}). This AI client only supports square boards.")

    size = height

    # 形状の厳密な検証 (形状が崩れている場合はサーバ側ロジックが破綻しているとみなす)
    if any(not isinstance(row, list) or len(row) != size for row in server_h_edges):
        raise ValueError(f"State synchronization failed: horizontalEdges has invalid shape, expected {size+1}x{size}.")

    ai_state = StateNegaMax(size)

    # current turn index
    current_turn_index = server_state.get("currentTurnIndex", 0)
    if not isinstance(current_turn_index, int) or current_turn_index not in (0, 1):
        raise ValueError(f"State synchronization failed: invalid currentTurnIndex: {current_turn_index!r}")
    ai_state.player = current_turn_index
    # restore edges
    server_v_edges = server_state.get("verticalEdges", [])
    if not isinstance(server_v_edges, list) or len(server_v_edges) != size or any(not isinstance(row, list) or len(row) != size + 1 for row in server_v_edges):
        raise ValueError(f"State synchronization failed: verticalEdges has invalid shape, expected {size}x{size+1}.")

    for r in range(size + 1):
        for c in range(size):
            ai_state.field[r][c][0] = server_h_edges[r][c]
    for r in range(size):
        for c in range(size + 1):
            ai_state.field[r][c][1] = server_v_edges[r][c]

    # restore boxes
    players = server_state.get("players", [])
    try:
        player_id_to_index = {p["id"]: i for i, p in enumerate(players)}
    except (TypeError, KeyError) as e:
        raise ValueError(f"State synchronization failed: invalid players payload: {players}") from e
    server_boxes = server_state.get("boxes", [])

    if not isinstance(server_boxes, list) or len(server_boxes) != size or any(not isinstance(row, list) or len(row) != size for row in server_boxes):
        raise ValueError(f"State synchronization failed: boxes has invalid shape, expected {size}x{size}.")

    for r in range(size):
        for c in range(size):
            s_box_owner_id = server_boxes[r][c]
            s_box_idx = player_id_to_index.get(s_box_owner_id, -1) if s_box_owner_id is not None else -1
            ai_state.boxes[r][c] = s_box_idx

    return ai_state
