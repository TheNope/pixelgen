import datetime
from pathlib import Path
import sys


from pixelgen import get_logger
from pixelgen.common.blocks import update_blocks
from pixelgen.config import get_config
from pixelgen.generate import create_output, generate_pixelart


def update():
    update_blocks()


def generate():
    logger = get_logger()
    config = get_config()
    start = datetime.datetime.now()

    image_path = Path(sys.argv[1])
    composition = generate_pixelart(logger, config, image_path)
    create_output(logger, composition)

    logger.info(f"Created pixelart in {datetime.datetime.now() - start}")
