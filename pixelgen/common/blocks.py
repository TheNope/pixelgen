from dataclasses import dataclass
from enum import Enum
from logging import Logger
from math import sqrt
from pathlib import Path
from typing import Any
from PIL import Image, ImageColor


class Difficulty(Enum):
    EASY = 1
    MEDIUM = 2
    HARD = 3
    UNOBTAINABLE = 9999


class BlockCategory(Enum):
    FLAMMABLE = 0
    MELTING = 1
    GRAVITY = 2
    LUMINOUS = 3
    CORAL = 4


class Direction(Enum):
    TOP = 0
    BOTTOM = 1
    SIDES = 2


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
    directions: list[Direction]
    luminous: bool
    powered: bool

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
        directions_list = data.get("directions", [])
        luminous = data.get("luminous", False)
        powered = data.get("powered", False)

        directions: list[Direction] = []
        for direction_item in directions_list:
            direction = Direction[direction_item.upper()]
            directions.append(direction)

        texture = Texture(
            filepath=dir / Path(filename),
            color=RGBColor.from_tuple(color),
            entropy=entropy,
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

        return texture

    def calculate_score(self, color: RGBColor) -> float:
        return self.color.calculate_score(color) * self.entropy

    def to_dict(self) -> dict[str, Any]:
        return_dict: dict[str, Any] = {}

        return_dict["filename"] = self.filepath.name
        return_dict["color"] = self.color.to_str()
        return_dict["entropy"] = self.entropy
        return_dict["luminous"] = self.luminous
        return_dict["powered"] = self.powered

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
