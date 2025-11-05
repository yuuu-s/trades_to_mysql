import asyncio
import json
import logging
import random
import websockets
from websockets import WebSocketException
from config import Settings
from parser import parse_trade

log = logging.getLogger("ws")

async def ws_consumer(cfg: Settings, queue, stop_event: asyncio.Event):
    backoff = 1
    while not stop_event.is_set():
        try:
            log.info("Connecting to %s", cfg.ws_url)
            async with websockets.connect(
                cfg.ws_url, ping_interval=cfg.ping_interval, ping_timeout=cfg.ping_timeout
            ) as ws:
                # subscribe per connection
                sub_msg = {"method": "SUBSCRIBE", "params": cfg.streams, "id": 1}
                await ws.send(json.dumps(sub_msg))
                log.info("Subscribed: %s", ", ".join(cfg.streams))

                # try to read the ack; if a data message arrives first, we’ll parse it below
                try:
                    first = await asyncio.wait_for(ws.recv(), timeout=5)
                    try:
                        obj = json.loads(first)
                        if isinstance(obj, dict) and obj.get("id") == 1 and obj.get("result") is None:
                            log.info("Subscription acknowledged")
                        else:
                            row = parse_trade(obj)
                            if row:
                                await queue.put(row)
                    except json.JSONDecodeError:
                        pass
                except asyncio.TimeoutError:
                    log.warning("No subscription ack (not critical), continuing…")

                backoff = 1  # reset after successful connect

                async for message in ws:
                    try:
                        obj = json.loads(message)
                        row = parse_trade(obj)
                        if row:
                            await queue.put(row)
                    except Exception as e:
                        log.debug("Skipping malformed message: %s", e)

        except asyncio.CancelledError:
            log.info("WS consumer cancelled")
            break
        except (WebSocketException, OSError) as e:
            # covers 24h server-side disconnects, transient net issues, DNS, etc.
            sleep_for = backoff + random.random()
            log.warning("WS disconnected (%s). Reconnecting in %.1fs", e, sleep_for)
            await asyncio.sleep(sleep_for)
            backoff = min(backoff * 2, 30)
        except Exception as e:
            sleep_for = backoff + random.random()
            log.exception("Unexpected WS error: %s. Reconnecting in %.1fs", e, sleep_for)
            await asyncio.sleep(sleep_for)
            backoff = min(backoff * 2, 30)

    log.info("WS consumer stopped")
