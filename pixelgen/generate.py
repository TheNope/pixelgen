import json
from logging import Logger
from pathlib import Path

from PIL import Image

from pixelgen.common import BLOCKS
from pixelgen.common.blocks import Block, RGBColor, Texture
from pixelgen.common.texture_tree import TEXTURE_TREE



def find_best_texture_match(color: RGBColor) -> tuple[Block, Texture]:
    if TEXTURE_TREE is None:
        raise ValueError("No blocks found")

    best_texture = TEXTURE_TREE.find_nearest_texture(color)

    if best_texture is None:
        raise ValueError("No blocks found")

    best_block = BLOCKS[best_texture[1]]

    return best_block, best_texture[0]


def generate_pixelart(
    logger: Logger, image_path: Path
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

                row.append(find_best_texture_match(pixel_color))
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

    with open("output.json", "wt") as output_json:
        json_str = json.dumps(requirements, indent=2)
        output_json.write(json_str)
