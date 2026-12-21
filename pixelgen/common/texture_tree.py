from cmath import inf
from dataclasses import dataclass
from typing import Callable
from pixelgen.common.blocks import RGBColor, Texture
from pixelgen.config import ProgramConfig


@dataclass
class TextureNode:
    texture: tuple[Texture, int]
    min_entropy: float
    min_colordiff: float
    leftChild: "TextureNode | None"
    rightChild: "TextureNode | None"

    @staticmethod
    def build_texture_tree(
        textures: list[tuple[Texture, int]],
        depth: int,
        min_entropy: float,
        min_colordiff: float
    ) -> "TextureNode | None":
        if not textures:
            return None

        axis = depth % 3

        sorted_textures = sorted(textures, key=lambda texture: texture[0].color[axis])
        median_index = len(sorted_textures) // 2
        median = sorted_textures[median_index]

        return TextureNode(
            texture=median,
            min_entropy=min_entropy,
            min_colordiff=min_colordiff,
            leftChild=TextureNode.build_texture_tree(
                sorted_textures[:median_index], depth + 1, min_entropy, min_colordiff
            ),
            rightChild=TextureNode.build_texture_tree(
                sorted_textures[median_index + 1 :], depth + 1, min_entropy, min_colordiff
            ),
        )

    def _lower_bound_score(
            self,
            consider_entropy: bool,
            consider_colordiff: bool,
            color: RGBColor,
            axis: int
        ) -> float:
        min_entropy = 1
        if consider_entropy:
            min_entropy = self.min_entropy

        min_colordiff = 1
        if consider_colordiff:
            min_colordiff = self.min_colordiff

        node_color = self.texture[0].color
        plane_dist = abs(color[axis] - node_color[axis])
        return min_entropy * min_colordiff * plane_dist

    def find_nearest_texture(
        self,
        config: ProgramConfig,
        color: RGBColor,
        condition: Callable[[ProgramConfig, tuple[Texture, int]], bool],
        depth: int = 0,
        best_texture: tuple[Texture, int] | None = None,
        best_texture_score: float = inf,
    ) -> tuple[Texture, int] | None:
        node_texture = self.texture
        node_color = node_texture[0].color
        node_score = node_texture[0].calculate_score(
            config.entropy,
            config.colordiff,
            color
        )

        if node_score < best_texture_score and condition(config, node_texture):
            best_texture = node_texture
            best_texture_score = node_score

        axis = depth % 3

        if color[axis] < node_color[axis]:
            near_child = self.leftChild
            far_child = self.rightChild
        else:
            near_child = self.rightChild
            far_child = self.leftChild

        if near_child is not None:
            best_texture = near_child.find_nearest_texture(
                config,
                color,
                condition,
                depth + 1,
                best_texture,
                best_texture_score
            )
            if best_texture is not None:
                best_texture_score = best_texture[0].calculate_score(
                    config.entropy,
                    config.colordiff,
                    color
                )

        lower_bound_score = self._lower_bound_score(
            config.entropy,
            config.colordiff,
            color,
            axis
        )

        if far_child is not None and lower_bound_score < best_texture_score:
            candidate = far_child.find_nearest_texture(
                config,
                color,
                condition,
                depth + 1,
                best_texture,
                best_texture_score
            )
            if candidate is not None:
                candidate_score = candidate[0].calculate_score(
                    config.entropy,
                    config.colordiff,
                    color
                )
                if candidate_score < best_texture_score:
                    best_texture = candidate
                    best_texture_score = candidate_score

        return best_texture
