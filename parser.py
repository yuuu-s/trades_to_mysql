import time
from typing import Any, Dict, Tuple

def parse_trade(obj: Dict[str, Any]) -> Tuple[str, int, int, int, str, str, bool, bool, int] | None:
    """
    Accepts either direct event or multiplex payload {stream, data}.
    Returns a tuple matching INSERT_SQL order or None if not a trade.
    Example in question:
    {"e":"trade","E":1761942814050,"s":"BTCUSDT","t":5414933077,"p":"109515.25000000",
     "q":"0.00006000","T":1761942814045,"m":true,"M":true}
    """
    data = obj.get("data", obj)
    if not isinstance(data, dict) or data.get("e") != "trade":
        return None

    symbol = data.get("s")
    trade_id = int(data.get("t"))
    event_time = int(data.get("E"))
    trade_time = int(data.get("T"))
    price = data.get("p")
    qty = data.get("q")
    is_buyer_maker = bool(data.get("m"))
    is_best_match = bool(data.get("M"))
    ingest_time_ms = int(time.time() * 1000)

    return (
        symbol,
        trade_id,
        event_time,
        trade_time,
        price,
        qty,
        is_buyer_maker,
        is_best_match,
        ingest_time_ms,
    )
