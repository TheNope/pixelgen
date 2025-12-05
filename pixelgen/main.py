import json
import sys

from PIL import Image

from pixelgen import load_blocks
from pixelgen.common.blocks import Block, Direction, RGBColor, Texture


def generate_pixelart():
    image_path = sys.argv[1]

    blocks = load_blocks.load_blocks()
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
                    raise TypeError("Input image is unsopported")

                pixel_color = RGBColor(pixel[0], pixel[1], pixel[2])  # type: ignore

                best_block = None
                best_texture = None
                best_texture_score = None
                for block in blocks:
                    for texture in block.textures:
                        # only sideway pixelart is supported for now
                        if Direction.SIDES not in texture.directions:
                            continue

                        score = texture.calculate_score(block, pixel_color)

                        if best_texture_score is None or score < best_texture_score:
                            best_block = block
                            best_texture = texture
                            best_texture_score = score

                if best_block is None or best_texture is None:
                    raise ValueError("No blocks found")
                row.append((best_block, best_texture))
            print((x * height + y) / total_pixels * 100, " %")
            result.append(row)

    output_image = Image.new(mode="RGB", size=(width * 16, height * 16))

    requirements: dict[str, int] = {}
    for row_count, row in enumerate(result):
        for column_count, match in enumerate(row):
            requirement = requirements.get(match[0].name)

            if requirement is None:
                requirements[match[0].name] = 1
            else:
                requirements[match[0].name] = requirement + 1

            offset = (row_count * 16, column_count * 16)
            output_image.paste(Image.open(match[1].filepath), offset)

        print((row_count * height + column_count) / total_pixels * 100, " %")

    output_image.save("output.png")

    with open("output.json", "wt") as output_json:
        json_str = json.dumps(requirements, indent=2)
        output_json.write(json_str)
