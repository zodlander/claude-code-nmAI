"""
Pathfinding module — BFS shortest path on a grid with walls and occupied tiles.
"""

from collections import deque


def build_wall_set(walls):
    """Convert wall list to a set of tuples for O(1) lookup."""
    return set(tuple(w) for w in walls)


def bfs(start, goal, walls_set, width, height, occupied=None):
    """
    BFS from start to goal, avoiding walls and optionally occupied tiles.
    
    Args:
        start: (x, y) tuple
        goal: (x, y) tuple
        walls_set: set of (x, y) wall positions
        width: grid width
        height: grid height
        occupied: set of (x, y) positions occupied by other bots (optional)
    
    Returns:
        List of (x, y) positions from start to goal (inclusive), or None if no path.
    """
    start = tuple(start)
    goal = tuple(goal)
    
    if start == goal:
        return [start]
    
    if occupied is None:
        occupied = set()
    
    visited = {start}
    queue = deque([(start, [start])])
    
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]  # up, down, left, right
    
    while queue:
        (x, y), path = queue.popleft()
        
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            pos = (nx, ny)
            
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            if pos in walls_set or pos in visited:
                continue
            # Allow moving TO the goal even if occupied (we need to reach it)
            if pos in occupied and pos != goal:
                continue
            
            new_path = path + [pos]
            
            if pos == goal:
                return new_path
            
            visited.add(pos)
            queue.append((pos, new_path))
    
    return None  # No path found


def next_move(start, goal, walls_set, width, height, occupied=None):
    """
    Get the next action to move from start toward goal.
    
    Returns:
        Action string: 'move_up', 'move_down', 'move_left', 'move_right', or 'wait'
    """
    path = bfs(start, goal, walls_set, width, height, occupied)
    
    if path is None or len(path) < 2:
        return "wait"
    
    next_pos = path[1]
    sx, sy = start
    nx, ny = next_pos
    
    dx = nx - sx
    dy = ny - sy
    
    if dx == 1:
        return "move_right"
    elif dx == -1:
        return "move_left"
    elif dy == 1:
        return "move_down"
    elif dy == -1:
        return "move_up"
    
    return "wait"


def path_length(start, goal, walls_set, width, height, occupied=None):
    """Get the length of the shortest path (number of steps), or float('inf') if unreachable."""
    path = bfs(start, goal, walls_set, width, height, occupied)
    if path is None:
        return float('inf')
    return len(path) - 1  # Subtract 1 because path includes start


def find_adjacent_walkable(item_pos, walls_set, width, height, occupied=None):
    """
    Find walkable cells adjacent to an item position (for pickup).
    Items are on shelves (walls), so we need to stand next to them.
    
    Returns:
        List of (x, y) positions adjacent to item_pos that are walkable.
    """
    if occupied is None:
        occupied = set()
    
    ix, iy = item_pos
    adjacent = []
    
    for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
        nx, ny = ix + dx, iy + dy
        pos = (nx, ny)
        if (0 <= nx < width and 0 <= ny < height 
                and pos not in walls_set and pos not in occupied):
            adjacent.append(pos)
    
    return adjacent
