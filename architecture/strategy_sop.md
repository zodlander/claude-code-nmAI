# Strategy SOP

## Overview
Each round, the strategy engine processes the full game state and produces one action per bot.

## Decision Pipeline (6 Phases)

```
Phase 1: Bots with active-order items in inventory → navigate to drop-off & deliver
Phase 2: Bots with full inventory (3 items) → navigate to drop-off & deliver
Phase 3: Idle bots → assign to pick up active order items (greedy closest-first)
Phase 4: Remaining idle bots → assign to pre-pick preview order items
Phase 5: Remaining bots with any inventory → go deliver
Phase 6: All remaining bots → wait
```

## Item Assignment Algorithm
- **Greedy closest-first**: For each (bot, item) pair, compute BFS distance to nearest adjacent walkable cell of the item
- **Sort by distance**, assign greedily
- **No duplicate targeting**: Once an item is assigned, no other bot can target it

## Pickup Rules
- Bot must be adjacent (Manhattan distance 1) to item shelf
- Bot inventory must not be full (max 3)
- Item ID must match an item on the map

## Drop-off Rules
- Bot must be standing ON the drop-off cell
- Only items matching the active order are delivered
- Non-matching items stay in inventory
- When order completes, next order activates and remaining inventory is re-checked

## Order Prioritization
- Active order items are highest priority
- Preview order items are picked by idle bots (pre-picking)
- Order completion bonus (+5) makes completing full orders much more valuable than individual items (+1)

## Collision Avoidance
- Other bots' positions are passed as obstacles to BFS
- Delivering bots have higher priority (processed first in pipeline)
- If no path exists, bot waits one round

## Learnings
<!-- Add any discovered edge cases or strategy improvements here -->
