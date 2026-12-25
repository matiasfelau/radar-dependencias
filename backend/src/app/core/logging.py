import logging


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    # httpx logs every URL, and the Telegram one includes the bot token.
    logging.getLogger("httpx").setLevel(logging.WARNING)
