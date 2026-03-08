# Game Loop SOP

## Overview
The bot connects to the game server via WebSocket and runs a round-based loop.

## Flow

```
1. Load token from .env
2. Connect to wss://game.ainm.no/ws?token=<jwt>
3. Loop:
   a. Receive message (JSON)
   b. If type == "game_over": log score, exit
   c. If type == "game_state": 
      - Pass state to compute_actions()
      - Send {"actions": [...]} back to server
   d. Repeat
```

## Error Handling
- **ConnectionClosed**: Token expired or server dropped us. Log and exit.
- **Timeout (>2s)**: Game will disconnect us. Log warning if response > 1.5s.
- **Invalid token**: Server returns error status code on connect. Log and exit.
- **Disconnect = game over**: No reconnect possible per game rules.

## Rate Limits
- 60s cooldown between games
- Max 40 games/hour
- Max 300 games/day per team

## Learnings
<!-- Add any discovered edge cases or server behaviors here -->
