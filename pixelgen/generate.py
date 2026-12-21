import json
from logging import Logger
from pathlib import Path

from PIL import Image

from pixelgen.common import BLOCKS, TEXTURE_TREE
from pixelgen.common.blocks import Block, Luminous, Powered, RGBColor, Texture
from pixelgen.config import ProgramConfig


def condition(config: ProgramConfig, texture_block_mapping: tuple[Texture, int]) -> bool:
    texture, block_index = texture_block_mapping
    block = BLOCKS[block_index]

    allowed = True
    allowed = allowed and not any(map(lambda v: v in config.excluded_categories, block.categories))
    allowed = allowed and block.difficulty not in config.excluded_difficulties
    allowed = allowed and any(map(lambda v: v in config.allowed_directions, texture.directions))

    allowed = allowed and (config.luminous is Luminous.EITHER or config.luminous == texture.luminous)
    allowed = allowed and (config.powered is Powered.EITHER or config.powered == texture.powered)

    return allowed


def find_best_texture_match(config: ProgramConfig, color: RGBColor) -> tuple[Block, Texture]:
    if TEXTURE_TREE is None:
        raise ValueError("No blocks found")

    match = TEXTURE_TREE.find_nearest_texture(config, color, condition)

    if match is None:
        raise ValueError("No texture fulfills the condition")
    
    best_texture, block_index = match
    best_block = BLOCKS[block_index]

    return best_block, best_texture


def generate_pixelart(
    logger: Logger, 
    config: ProgramConfig, 
    image_path: Path
) -> list[list[tuple[Block, Texture]]]:
    result: list[list[tuple[Block, Texture]]] = []

    with Image.open(image_path).convert("RGB") as image:
        width = image.width
        height = image.height
        total_pixels = width * height

        for x in range(0, width):
            row: list[tuple[Block, Texture]] = []
            for y in range(0, height):
                pixel = image.getpixel((x, y))

                if pixel is float or None:
                    raise TypeError("Input image is unsupported")

                pixel_color = RGBColor(pixel[0], pixel[1], pixel[2])  # type: ignore

                row.append(find_best_texture_match(config, pixel_color))
            logger.info(
                f"Generating pixel art: {round((x * height + y) / total_pixels * 100)} %"
            )
            result.append(row)

    return result


def create_output(logger, composition: list[list[tuple[Block, Texture]]]):
    width = len(composition)
    height = len(composition[0])
    total_pixels = width * height

    output_image = Image.new(mode="RGBA", size=(width * 16, height * 16))

    requirements: dict[str, int] = {}
    for row_count, row in enumerate(composition):
        for column_count, match in enumerate(row):
            requirement = requirements.get(match[0].name)

            if requirement is None:
                requirements[match[0].name] = 1
            else:
                requirements[match[0].name] = requirement + 1

            offset = (row_count * 16, column_count * 16)
            output_image.paste(Image.open(match[1].filepath), offset)

        logger.info(
            f"Creating image: {round((row_count * height + column_count) / total_pixels * 100)} %"
        )

    output_image.save("output.png")

    inversed_composition: list[list[str]] = [[""] * width for i in range(height)]

    for row_index, row in enumerate(composition):
        for block_index, block in enumerate(row):
            inversed_composition[height - block_index - 1][row_index] = block[0].name

    output = {
        "requirements": dict(sorted(requirements.items(), key=lambda item: item[1], reverse=True)),
        "composition:": inversed_composition
    }

    output_json_str = json.dumps(output, indent=2)

    with open("output.json", "wt") as output_json:
        output_json.write(output_json_str)
