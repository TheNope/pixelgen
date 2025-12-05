from pixelgen.common import load_blocks
from pixelgen.common.blocks import Block, Texture

BLOCKS: list[Block] = load_blocks.load_blocks()


def get_textures_block_index_mapping() -> list[tuple[Texture, int]]:
    mapping: list[tuple[Texture, int]] = []

    for block_index, block in enumerate(BLOCKS):
        for texture in block.textures:
            mapping.append((texture, block_index))

    return mapping


TEXTURES_BLOCK_INDEX_MAPPING = get_textures_block_index_mapping()
