"""
Grocery Bot — Main WebSocket game loop.

Usage:
    python tools/bot.py

Requires GAME_TOKEN in .env file.
Get a token by clicking "Play" on a map at https://app.ainm.no/challenge
"""

import asyncio
import json
import os
import sys
import time

# Add tools directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import websockets
from strategy import compute_actions

# Load token from .env
def load_token():
    """Load GAME_TOKEN from .env file."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
    
    if not os.path.exists(env_path):
        print("❌ .env file not found. Create one with GAME_TOKEN=<your_token>")
        sys.exit(1)
    
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("GAME_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"').strip("'")
                if token and token != "<paste_your_token_here>":
                    return token
    
    print("❌ GAME_TOKEN not set in .env file.")
    print("   Get a token by clicking 'Play' at https://app.ainm.no/challenge")
    print("   Then add it to .env: GAME_TOKEN=<your_token>")
    sys.exit(1)


async def play():
    """Main game loop — connect, receive state, send actions."""
    token = load_token()
    ws_url = f"wss://game.ainm.no/ws?token={token}"
    
    print(f"🔌 Connecting to game server...")
    
    try:
        async with websockets.connect(ws_url) as ws:
            print("✅ Connected! Waiting for game state...")
            round_times = []
            
            while True:
                # Receive game state
                raw = await ws.recv()
                msg = json.loads(raw)
                
                # Handle game over
                if msg.get("type") == "game_over":
                    print(f"\n🏁 Game Over!")
                    print(f"   Score:  {msg.get('score', '?')}")
                    print(f"   Items:  {msg.get('items', '?')}")
                    print(f"   Orders: {msg.get('orders', '?')}")
                    
                    if round_times:
                        avg_time = sum(round_times) / len(round_times)
                        max_time = max(round_times)
                        print(f"   Avg response: {avg_time*1000:.1f}ms")
                        print(f"   Max response: {max_time*1000:.1f}ms")
                    break
                
                # Handle game state
                if msg.get("type") == "game_state":
                    round_num = msg.get("round", 0)
                    max_rounds = msg.get("max_rounds", 300)
                    score = msg.get("score", 0)
                    num_bots = len(msg.get("bots", []))
                    
                    # Compute actions with timing
                    start_time = time.time()
                    actions = compute_actions(msg)
                    elapsed = time.time() - start_time
                    round_times.append(elapsed)
                    
                    # Status output every 10 rounds
                    if round_num % 10 == 0:
                        active_order = next(
                            (o for o in msg.get("orders", []) if o["status"] == "active"), 
                            None
                        )
                        order_info = ""
                        if active_order:
                            delivered = len(active_order["items_delivered"])
                            total = len(active_order["items_required"])
                            order_info = f" | Order: {delivered}/{total}"
                        
                        print(
                            f"  Round {round_num:3d}/{max_rounds} | "
                            f"Score: {score:3d} | "
                            f"Bots: {num_bots}{order_info} | "
                            f"{elapsed*1000:.0f}ms"
                        )
                    
                    # Safety check: warn if response is slow
                    if elapsed > 1.5:
                        print(f"  ⚠️  Round {round_num}: Response took {elapsed:.2f}s (limit is 2s!)")
                    
                    # Send actions
                    response = json.dumps({"actions": actions})
                    await ws.send(response)
                
                else:
                    # Unknown message type
                    print(f"  ❓ Unknown message type: {msg.get('type', 'none')}")
    
    except websockets.exceptions.ConnectionClosed as e:
        print(f"\n❌ Connection closed: {e}")
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"\n❌ Connection failed (invalid token?): {e}")
    except ConnectionRefusedError:
        print(f"\n❌ Connection refused. Server may be down.")
    except Exception as e:
        print(f"\n❌ Error: {type(e).__name__}: {e}")


if __name__ == "__main__":
    print("🤖 Grocery Bot — NM i AI 2026")
    print("=" * 40)
    asyncio.run(play())
