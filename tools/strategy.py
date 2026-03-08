"""
Strategy module — Bot coordination, item assignment, and order fulfillment.
"""

from pathfinding import build_wall_set, bfs, next_move, path_length, find_adjacent_walkable


def get_needed_items(order):
    """
    Get list of item types still needed for an order.
    
    Returns:
        List of item type strings still needed.
    """
    if order is None:
        return []
    
    needed = list(order["items_required"])
    for delivered in order["items_delivered"]:
        if delivered in needed:
            needed.remove(delivered)
    return needed


def get_active_order(orders):
    """Get the current active order, or None."""
    for order in orders:
        if order["status"] == "active":
            return order
    return None


def get_preview_order(orders):
    """Get the preview (next) order, or None."""
    for order in orders:
        if order["status"] == "preview":
            return order
    return None


def find_items_on_map(items, needed_types):
    """
    Find items on the map that match needed types.
    
    Args:
        items: list of item dicts from game state
        needed_types: list of type strings needed
    
    Returns:
        List of matching item dicts, one per needed type (no duplicates).
    """
    remaining = list(needed_types)
    matched = []
    
    for item in items:
        if item["type"] in remaining:
            matched.append(item)
            remaining.remove(item["type"])
    
    return matched


def assign_items_to_bots(bots, target_items, walls_set, width, height, occupied_set):
    """
    Assign items to bots using greedy closest-first strategy.
    No two bots target the same item.
    
    Args:
        bots: list of bot dicts (only those available for assignment)
        target_items: list of item dicts to assign
        walls_set: set of wall positions
        width, height: grid dimensions
        occupied_set: set of occupied positions
    
    Returns:
        Dict mapping bot_id -> item dict (assignment)
    """
    assignments = {}
    assigned_items = set()
    
    # Build list of (distance, bot_id, item_id, item) pairs
    candidates = []
    for bot in bots:
        bot_pos = tuple(bot["position"])
        for item in target_items:
            if item["id"] in assigned_items:
                continue
            # Find adjacent cells to the item (where bot needs to stand for pickup)
            adj_cells = find_adjacent_walkable(
                item["position"], walls_set, width, height
            )
            if not adj_cells:
                continue
            # Use minimum distance to any adjacent cell
            min_dist = float('inf')
            for cell in adj_cells:
                dist = path_length(bot_pos, cell, walls_set, width, height, occupied_set)
                min_dist = min(min_dist, dist)
            candidates.append((min_dist, bot["id"], item["id"], item))
    
    # Sort by distance (greedy closest-first)
    candidates.sort(key=lambda x: x[0])
    
    assigned_bots = set()
    for dist, bot_id, item_id, item in candidates:
        if bot_id in assigned_bots or item_id in assigned_items:
            continue
        if dist == float('inf'):
            continue
        assignments[bot_id] = item
        assigned_bots.add(bot_id)
        assigned_items.add(item_id)
    
    return assignments


def find_nearest_dropoff(bot_pos, drop_off_zones, walls_set, width, height, occupied_set):
    """Find the nearest drop-off zone to the bot."""
    best_dist = float('inf')
    best_zone = None
    
    for zone in drop_off_zones:
        zone_tuple = tuple(zone)
        dist = path_length(bot_pos, zone_tuple, walls_set, width, height, occupied_set)
        if dist < best_dist:
            best_dist = dist
            best_zone = zone_tuple
    
    return best_zone


def compute_actions(state):
    """
    Main strategy function. Takes game state, returns list of action dicts.
    
    This is the brain of the bot — called once per round.
    """
    grid = state["grid"]
    walls_set = build_wall_set(grid["walls"])
    width = grid["width"]
    height = grid["height"]
    bots = state["bots"]
    items = state["items"]
    orders = state["orders"]
    drop_off_zones = state.get("drop_off_zones", [state["drop_off"]])
    
    # Build occupied set (all bot positions)
    all_bot_positions = {tuple(bot["position"]) for bot in bots}
    
    active_order = get_active_order(orders)
    preview_order = get_preview_order(orders)
    
    # Items needed for active order
    active_needed = get_needed_items(active_order)
    
    # Items already in bot inventories that match active order
    items_in_transit = []
    for bot in bots:
        for inv_item in bot["inventory"]:
            if inv_item in active_needed:
                items_in_transit.append(inv_item)
    
    # Remove in-transit items from needed count
    active_still_needed = list(active_needed)
    for item_type in items_in_transit:
        if item_type in active_still_needed:
            active_still_needed.remove(item_type)
    
    # Find map items matching active order needs
    active_target_items = find_items_on_map(items, active_still_needed)
    
    # Find map items matching preview order needs (for pre-picking)
    preview_needed = get_needed_items(preview_order)
    preview_target_items = find_items_on_map(items, preview_needed)
    
    actions = []
    assigned_item_ids = set()  # Track assigned items to avoid duplicates
    bots_with_actions = set()  # Track bots that already have actions
    
    # === Phase 1: Bots with inventory items for active order → deliver ===
    for bot in bots:
        bot_pos = tuple(bot["position"])
        has_active_items = any(
            inv_item in active_needed for inv_item in bot["inventory"]
        ) if active_order else False
        
        if bot["inventory"] and has_active_items:
            # Check if bot is on a drop-off zone
            if list(bot_pos) in drop_off_zones or bot_pos in {tuple(z) for z in drop_off_zones}:
                actions.append({"bot": bot["id"], "action": "drop_off"})
                bots_with_actions.add(bot["id"])
                continue
            
            # Navigate to nearest drop-off
            occupied = all_bot_positions - {bot_pos}
            target_zone = find_nearest_dropoff(bot_pos, drop_off_zones, walls_set, width, height, occupied)
            if target_zone:
                action = next_move(bot_pos, target_zone, walls_set, width, height, occupied)
                actions.append({"bot": bot["id"], "action": action})
                bots_with_actions.add(bot["id"])
                continue
    
    # === Phase 2: Bots with full inventory → deliver regardless ===
    for bot in bots:
        if bot["id"] in bots_with_actions:
            continue
        
        bot_pos = tuple(bot["position"])
        
        if len(bot["inventory"]) >= 3:
            if list(bot_pos) in drop_off_zones or bot_pos in {tuple(z) for z in drop_off_zones}:
                actions.append({"bot": bot["id"], "action": "drop_off"})
                bots_with_actions.add(bot["id"])
                continue
            
            occupied = all_bot_positions - {bot_pos}
            target_zone = find_nearest_dropoff(bot_pos, drop_off_zones, walls_set, width, height, occupied)
            if target_zone:
                action = next_move(bot_pos, target_zone, walls_set, width, height, occupied)
                actions.append({"bot": bot["id"], "action": action})
                bots_with_actions.add(bot["id"])
                continue
    
    # === Phase 3: Assign idle bots to pick up active order items ===
    available_bots = [b for b in bots if b["id"] not in bots_with_actions and len(b["inventory"]) < 3]
    unassigned_active_items = [it for it in active_target_items if it["id"] not in assigned_item_ids]
    
    if available_bots and unassigned_active_items:
        occupied = all_bot_positions  # Consider all bots as obstacles
        assignments = assign_items_to_bots(
            available_bots, unassigned_active_items, walls_set, width, height, occupied
        )
        
        for bot_id, item in assignments.items():
            bot = next(b for b in bots if b["id"] == bot_id)
            bot_pos = tuple(bot["position"])
            item_pos = tuple(item["position"])
            
            # Check if adjacent → pick up
            if abs(item_pos[0] - bot_pos[0]) + abs(item_pos[1] - bot_pos[1]) == 1:
                actions.append({"bot": bot_id, "action": "pick_up", "item_id": item["id"]})
            else:
                # Navigate to an adjacent cell of the item
                adj_cells = find_adjacent_walkable(item_pos, walls_set, width, height)
                if adj_cells:
                    # Pick the closest adjacent cell
                    occupied_for_nav = all_bot_positions - {bot_pos}
                    best_cell = min(adj_cells, key=lambda c: path_length(bot_pos, c, walls_set, width, height, occupied_for_nav))
                    action = next_move(bot_pos, best_cell, walls_set, width, height, occupied_for_nav)
                    actions.append({"bot": bot_id, "action": action})
                else:
                    actions.append({"bot": bot_id, "action": "wait"})
            
            bots_with_actions.add(bot_id)
            assigned_item_ids.add(item["id"])
    
    # === Phase 4: Assign remaining idle bots to preview order items (pre-pick) ===
    available_bots = [b for b in bots if b["id"] not in bots_with_actions and len(b["inventory"]) < 3]
    unassigned_preview_items = [it for it in preview_target_items if it["id"] not in assigned_item_ids]
    
    if available_bots and unassigned_preview_items:
        occupied = all_bot_positions
        assignments = assign_items_to_bots(
            available_bots, unassigned_preview_items, walls_set, width, height, occupied
        )
        
        for bot_id, item in assignments.items():
            bot = next(b for b in bots if b["id"] == bot_id)
            bot_pos = tuple(bot["position"])
            item_pos = tuple(item["position"])
            
            if abs(item_pos[0] - bot_pos[0]) + abs(item_pos[1] - bot_pos[1]) == 1:
                actions.append({"bot": bot_id, "action": "pick_up", "item_id": item["id"]})
            else:
                adj_cells = find_adjacent_walkable(item_pos, walls_set, width, height)
                if adj_cells:
                    occupied_for_nav = all_bot_positions - {bot_pos}
                    best_cell = min(adj_cells, key=lambda c: path_length(bot_pos, c, walls_set, width, height, occupied_for_nav))
                    action = next_move(bot_pos, best_cell, walls_set, width, height, occupied_for_nav)
                    actions.append({"bot": bot_id, "action": action})
                else:
                    actions.append({"bot": bot_id, "action": "wait"})
            
            bots_with_actions.add(bot_id)
            assigned_item_ids.add(item["id"])
    
    # === Phase 5: Any remaining bots with inventory → go deliver ===
    for bot in bots:
        if bot["id"] in bots_with_actions:
            continue
        
        bot_pos = tuple(bot["position"])
        
        if bot["inventory"]:
            if list(bot_pos) in drop_off_zones or bot_pos in {tuple(z) for z in drop_off_zones}:
                actions.append({"bot": bot["id"], "action": "drop_off"})
            else:
                occupied = all_bot_positions - {bot_pos}
                target_zone = find_nearest_dropoff(bot_pos, drop_off_zones, walls_set, width, height, occupied)
                if target_zone:
                    action = next_move(bot_pos, target_zone, walls_set, width, height, occupied)
                    actions.append({"bot": bot["id"], "action": action})
                else:
                    actions.append({"bot": bot["id"], "action": "wait"})
            bots_with_actions.add(bot["id"])
    
    # === Phase 6: Remaining bots → wait ===
    for bot in bots:
        if bot["id"] not in bots_with_actions:
            actions.append({"bot": bot["id"], "action": "wait"})
    
    return actions
