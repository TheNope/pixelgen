from pathlib import Path

import json

from pixelgen import get_logger
from pixelgen.common.blocks import Block


def load_blocks(calculate_texture_values: bool = False) -> list[Block]:
    logger = get_logger()
    blocks: list[Block] = []
    block_dirs = Path.iterdir(Path("blocks"))

    for block_dir in block_dirs:
        json_filepath = Path(f"{block_dir.name}.json")

        if not (block_dir / json_filepath).exists():
            logger.warning(f"{json_filepath} not found.")
            continue

        with open(block_dir / json_filepath, "r") as json_file:
            json_str = json_file.read()
            json_data = json.loads(json_str)
            block = Block.from_dict(
                logger, block_dir, json_data, calculate_texture_values
            )
            blocks.append(block)

    return blocks


def update_blocks():
    blocks = load_blocks(calculate_texture_values=True)
    blocks_dir = Path("blocks")

    for block in blocks:
        block_dir = Path(block.name)
        json_filepath = Path(f"{block.name}.json")

        with open(blocks_dir / block_dir / json_filepath, "wt") as block_json:
            block_json.write(json.dumps(block.to_dict(), indent=2))
