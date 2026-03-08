# 🔍 Findings

## Research, Discoveries & Constraints

*Updated: 2026-03-08*

---

### Game: Grocery Bot Challenge (NM i AI 2026)

**Source:** [app.ainm.no/docs/game](https://app.ainm.no/docs/game)

**What it is:** A pre-competition warm-up for NM i AI 2026 (Norwegian AI Championship, March 19-22). Build a bot that controls a swarm of workers in a procedurally generated grocery store. Bots navigate the store, pick items from shelves, and deliver them to drop-off zones to fulfill orders sequentially.

### Key Mechanics
- **WebSocket protocol** — connect to `wss://game.ainm.no/ws?token=<jwt>`
- **Token** — obtained by clicking "Play" on a map at app.ainm.no/challenge (manual, browser)
- **Game loop** — server sends full game state each round → bot responds with actions within 2s
- **300 rounds max** (500 on Nightmare), 120s wall-clock (300s on Nightmare)
- **Stateless** — full visibility, entire map visible every round
- **Deterministic daily maps** — same day = same game (item placement + orders)

### Scoring
- Leaderboard = sum of best score on each of 5 maps
- Each delivered item = +1 point
- Completing an entire order = +5 bonus
- **Strategy takeaway:** +5 order completion bonus is worth 5 individual items, so prioritize completing orders over cherry-picking items

### Orders
- **Sequential** — one active, one preview, infinite generation
- Can only deliver items for active order
- Preview items can be pre-picked (stay in inventory)
- When active order completes → next order activates → remaining inventory items re-checked

### Critical Constraints
- **Collision** — bots block each other (no two on same tile, except spawn)
- **Inventory limit** — 3 items per bot
- **Pickup** — must be adjacent (Manhattan distance 1) to shelf
- **Drop-off** — must be standing on drop-off cell
- **Rate limits** — 60s cooldown between games, max 40/hour, 300/day per team
- **Disconnect = game over** — no reconnect

### MCP Server Available
The competition provides an MCP server for Claude Code:
```
claude mcp add --transport http nmiai https://mcp-docs.ainm.no/mcp
```
