from dataclasses import dataclass
from enum import Enum
import json
from logging import Logger
from math import sqrt
from pathlib import Path
from typing import Any
from PIL import Image, ImageColor

from pixelgen import get_logger


class Difficulty(Enum):
    EASY = 1
    MEDIUM = 2
    HARD = 3
    UNOBTAINABLE = 9999


class BlockCategory(Enum):
    TRANSPARENT = 0
    FLAMMABLE = 1
    MELTING = 2
    GRAVITY = 3
    CORAL = 4


class Direction(Enum):
    TOP = 0
    BOTTOM = 1
    SIDES = 2


class Luminous(Enum):
    EITHER = 0
    ON = 1
    OFF = 2


class Powered(Enum):
    EITHER = 0
    ON = 1
    OFF = 2


@dataclass
class RGBColor:
    red: int
    green: int
    blue: int

    def __getitem__(self, index) -> int:
        if index == 0:
            return self.red
        elif index == 1:
            return self.green
        elif index == 2:
            return self.blue

        raise KeyError(
            f"Index {index} out of range for class {self.__class__.__name__}"
        )
    
    @property
    def brightness(self) -> float:
        return (self.red + self.green + self.blue) / 3

    @staticmethod
    def from_tuple(
        tuple: tuple[int, int, int] | tuple[int, int, int, int],
    ) -> "RGBColor":
        return RGBColor(red=tuple[0], green=tuple[1], blue=tuple[2])

    def to_str(self) -> str:
        return f"#{'{:02x}'.format(self.red)}{'{:02x}'.format(self.green)}{'{:02x}'.format(self.blue)}"

    def calculate_score(self, other: "RGBColor") -> float:
        diff_red = self.red - other.red
        diff_green = self.green - other.green
        diff_blue = self.blue - other.blue

        return sqrt(pow(diff_red, 2) + pow(diff_green, 2) + pow(diff_blue, 2))


@dataclass
class Texture:
    filepath: Path
    color: RGBColor
    entropy: float
    colordiff: float
    directions: list[Direction]
    luminous: Luminous
    powered: Powered

    @staticmethod
    def from_dict(
        logger: Logger,
        dir: Path,
        data: dict[str, Any],
        calculate_texture_values: bool = False,
    ) -> "Texture":
        filename = data.get("filename", "")
        color = ImageColor.getrgb(data.get("color", "#000000"))
        entropy = data.get("entropy", 0)
        colordiff = data.get("colordiff", 0)
        directions_list = data.get("directions", [])
        luminous = Luminous.ON if data.get("luminous", False) else Luminous.OFF
        powered = Powered.ON if data.get("powered", False) else Powered.OFF

        directions: list[Direction] = []
        for direction_item in directions_list:
            direction = Direction[direction_item.upper()]
            directions.append(direction)

        texture = Texture(
            filepath=dir / Path(filename),
            color=RGBColor.from_tuple(color),
            entropy=entropy,
            colordiff=colordiff,
            directions=directions,
            luminous=luminous,
            powered=powered,
        )

        if calculate_texture_values:
            logger.info(
                f"Calculating texture data for texture: {texture.filepath.name}"
            )
            texture.calculate_color()
            texture.calculate_entropy()
            texture.calculate_colordiff()

        return texture

    def calculate_score(
            self,
            consider_entropy: bool,
            consider_colordiff: bool,
            color: RGBColor
        ) -> float:

        entropy = 1
        if consider_entropy:
            entropy = self.entropy

        colordiff = 1
        if consider_colordiff:
            colordiff = self.colordiff
            
        return self.color.calculate_score(color) * entropy * colordiff

    def to_dict(self) -> dict[str, Any]:
        return_dict: dict[str, Any] = {}

        return_dict["filename"] = self.filepath.name
        return_dict["color"] = self.color.to_str()
        return_dict["entropy"] = self.entropy
        return_dict["colordiff"] = self.colordiff
        return_dict["luminous"] = True if self.luminous == Luminous.ON else False
        return_dict["powered"] = True if self.powered == Powered.ON else False

        directions: list[str] = []
        for direction_item in self.directions:
            directions.append(direction_item.name.lower())
        return_dict["directions"] = directions

        return return_dict

    def calculate_color(self) -> RGBColor:
        with Image.open(self.filepath).convert("RGB") as image:
            width = image.width
            height = image.height

            r, g, b = image.split()
            histogram_r = r.histogram()
            histogram_g = g.histogram()
            histogram_b = b.histogram()
            avg_r = 0
            avg_g = 0
            avg_b = 0

            for index, count in enumerate(histogram_r):
                avg_r += index * count
            for index, count in enumerate(histogram_g):
                avg_g += index * count
            for index, count in enumerate(histogram_b):
                avg_b += index * count

        total_pixels = width * height
        if total_pixels <= 0:
            raise ValueError("This texture is unsupported")

        self.color = RGBColor(
            int(avg_r / total_pixels),
            int(avg_g / total_pixels),
            int(avg_b / total_pixels),
        )
        return self.color

    def calculate_entropy(self) -> float:
        with Image.open(self.filepath).convert("RGB") as image:
            self.entropy = image.entropy()
            return self.entropy
        
    def calculate_colordiff(self) -> float:
        with Image.open(self.filepath).convert("RGB") as image:
            colors = list(map(lambda color: RGBColor.from_tuple(color[1]), image.getcolors())) # type: ignore
            sorted_colors = sorted(colors, key=lambda color: color.brightness)

            self.colordiff = pow(2.718, (sorted_colors[len(sorted_colors) - 1].brightness - sorted_colors[0].brightness) / 128)
            return self.colordiff


@dataclass
class Block:
    name: str
    difficulty: Difficulty
    categories: list[BlockCategory]
    textures: list[Texture]

    @staticmethod
    def from_dict(
        logger: Logger,
        dir: Path,
        data: dict[str, Any],
        calculate_texture_values: bool = False,
    ) -> "Block":
        name = data.get("name", "")
        difficulty = Difficulty[data.get("difficulty", "unobtainable").upper()]
        categories_list = data.get("categories", [])
        textures_list = data.get("textures", [])

        categories: list[BlockCategory] = []
        for category_item in categories_list:
            category = BlockCategory[category_item.upper()]
            categories.append(category)

        textures: list[Texture] = []
        for texture_item in textures_list:
            texture = Texture.from_dict(
                logger, dir, texture_item, calculate_texture_values
            )
            textures.append(texture)

        return Block(
            name=name, difficulty=difficulty, categories=categories, textures=textures
        )

    def to_dict(self) -> dict[str, Any]:
        return_dict: dict[str, Any] = {}

        return_dict["name"] = self.name
        return_dict["difficulty"] = self.difficulty.name.lower()

        categories: list[str] = []
        for category_item in self.categories:
            categories.append(category_item.name.lower())
        return_dict["categories"] = categories

        textures: list[Any] = []
        for texture_item in self.textures:
            textures.append(texture_item.to_dict())
        return_dict["textures"] = textures

        return return_dict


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
