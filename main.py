import asyncio
import logging
import signal
import contextlib

from config import load_settings
from logging_setup import setup_logging
from db import mysql_pool, db_writer
from ws_consumer import ws_consumer


log = logging.getLogger("app")

async def async_main():
    cfg = load_settings()
    setup_logging(level=cfg.log_level, log_file=cfg.log_file)
    log.info("Starting with settings: streams=%s, db=%s@%s:%s/%s",
             cfg.streams, cfg.mysql_user, cfg.mysql_host, cfg.mysql_port, cfg.mysql_db)

    queue: asyncio.Queue = asyncio.Queue(maxsize=10_000)
    stop_event = asyncio.Event()

    loop = asyncio.get_running_loop()
    def _stop():
        log.info("Shutdown signal received")
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _stop)
        except NotImplementedError:
            pass  # Windows

    async with mysql_pool(cfg) as pool:
        writer_task = asyncio.create_task(db_writer(queue, pool, cfg.batch_size, cfg.batch_interval_sec))
        ws_task = asyncio.create_task(ws_consumer(cfg, queue, stop_event))

        await stop_event.wait()  # wait for Ctrl+C or external stop
        # drain
        await queue.put(None)
        await writer_task
        ws_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await ws_task

    log.info("Stopped cleanly")

def main():
    asyncio.run(async_main())

if __name__ == "__main__":
    main()
