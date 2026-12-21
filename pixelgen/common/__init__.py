from pixelgen.common import blocks
from pixelgen.common.blocks import Block, Texture
from pixelgen.common.texture_tree import TextureNode

BLOCKS: list[Block] = blocks.load_blocks()


def get_textures_block_index_mapping() -> list[tuple[Texture, int]]:
    mapping: list[tuple[Texture, int]] = []

    for block_index, block in enumerate(BLOCKS):
        for texture in block.textures:
            mapping.append((texture, block_index))

    return mapping


TEXTURES_BLOCK_INDEX_MAPPING = get_textures_block_index_mapping()

MIN_ENTROPY = min(TEXTURES_BLOCK_INDEX_MAPPING, key=lambda texture: texture[0].entropy)[
    0
].entropy

MIN_COLORDIFF = min(TEXTURES_BLOCK_INDEX_MAPPING, key=lambda texture: texture[0].colordiff)[
    0
].colordiff

TEXTURE_TREE = TextureNode.build_texture_tree(
    TEXTURES_BLOCK_INDEX_MAPPING, 0, MIN_ENTROPY, MIN_COLORDIFF
)
