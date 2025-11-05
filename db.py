import time
import logging
from contextlib import asynccontextmanager
import aiomysql
from config import Settings

log = logging.getLogger("db")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS trades_spot (
  symbol         VARCHAR(20)      NOT NULL,
  trade_id       BIGINT UNSIGNED  NOT NULL,
  event_time_ms  BIGINT           NOT NULL,
  trade_time_ms  BIGINT           NOT NULL,
  price          DECIMAL(20,8)    NOT NULL,
  qty            DECIMAL(20,8)    NOT NULL,
  is_buyer_maker BOOLEAN          NOT NULL,
  is_best_match  BOOLEAN          NOT NULL,
  ingest_time_ms BIGINT           NOT NULL,
  PRIMARY KEY (symbol, trade_id),
  KEY idx_symbol_event (symbol, event_time_ms)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

INSERT_SQL = """
INSERT IGNORE INTO trades_spot (
  symbol, trade_id, event_time_ms, trade_time_ms,
  price, qty, is_buyer_maker, is_best_match, ingest_time_ms
) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s);
"""

@asynccontextmanager
async def mysql_pool(cfg: Settings):
    log.info("Creating MySQL pool %s@%s:%s/%s", cfg.mysql_user, cfg.mysql_host, cfg.mysql_port, cfg.mysql_db)
    pool = await aiomysql.create_pool(
        host=cfg.mysql_host,
        port=cfg.mysql_port,
        user=cfg.mysql_user,
        password=cfg.mysql_password,
        db=cfg.mysql_db,
        autocommit=False,
        minsize=1,
        maxsize=5,
        charset="utf8mb4",
    )
    try:
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(SCHEMA_SQL)
            await conn.commit()
        yield pool
    finally:
        log.info("Closing MySQL pool")
        pool.close()
        await pool.wait_closed()

async def db_writer(queue, pool, batch_size: int, batch_interval_sec: float):
    """
    Pulls parsed rows from queue and writes to MySQL in batches.
    """
    log.info("DB writer started (batch_size=%s, batch_interval=%ss)", batch_size, batch_interval_sec)
    buf = []
    last_flush = time.time()

    async def flush():
        nonlocal buf
        if not buf:
            return
        t0 = time.time()
        async with pool.acquire() as conn:
            try:
                async with conn.cursor() as cur:
                    await cur.executemany(INSERT_SQL, buf)
                await conn.commit()
                log.info("Flushed %d rows in %.3fs", len(buf), time.time() - t0)
            except Exception as e:
                log.exception("DB flush failed, rolling back: %s", e)
                await conn.rollback()
        buf = []

    while True:
        now = time.time()
        if buf and (now - last_flush) >= batch_interval_sec:
            await flush()
            last_flush = now

        try:
            item = await queue.get()
        except Exception:
            continue

        if item is None:  # sentinel for shutdown
            break

        buf.append(item)
        if len(buf) >= batch_size:
            await flush()
            last_flush = time.time()

    await flush()
    log.info("DB writer stopped")
