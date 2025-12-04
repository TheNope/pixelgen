import logging


def get_logger() -> logging.Logger:
    logger = logging.Logger(
        name="pixelgen-logger",
        level=logging.INFO,
    )
    logger.addHandler(logging.StreamHandler())
    return logger
