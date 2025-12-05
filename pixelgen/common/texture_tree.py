from dataclasses import dataclass
from pixelgen.common import TEXTURES_BLOCK_INDEX_MAPPING
from pixelgen.common.blocks import RGBColor, Texture

MIN_ENTROPY = min(TEXTURES_BLOCK_INDEX_MAPPING, key=lambda texture: texture[0].entropy)[0].entropy


@dataclass
class TextureNode:
    texture: tuple[Texture, int]
    leftChild: "TextureNode | None"
    rightChild: "TextureNode | None"

    @staticmethod
    def build_texture_tree(
        textures: list[tuple[Texture, int]], depth: int
    ) -> "TextureNode | None":
        if not textures:
            return None

        axis = depth % 3

        sorted_textures = sorted(textures, key=lambda texture: texture[0].color[axis])
        median_index = len(sorted_textures) // 2
        median = sorted_textures[median_index]

        return TextureNode(
            texture=median,
            leftChild=TextureNode.build_texture_tree(
                sorted_textures[:median_index], depth + 1
            ),
            rightChild=TextureNode.build_texture_tree(
                sorted_textures[median_index + 1 :], depth + 1
            ),
        )

    def find_nearest_texture(
        self,
        color: RGBColor,
        depth: int = 0,
        best_texture: tuple[Texture, int] | None = None,
        best_texture_score: float = 99999,
    ) -> tuple[Texture, int]:
        node_texture = self.texture
        node_color = node_texture[0].color
        node_score = node_texture[0].calculate_score(color)

        if node_score < best_texture_score:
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
                color, depth + 1, best_texture, best_texture_score
            )
            best_texture_score = best_texture[0].calculate_score(color)

        plane_dist = abs(color[axis] - node_color[axis])
        lower_bound_score = MIN_ENTROPY * plane_dist

        if far_child is not None and lower_bound_score < best_texture_score:
            candidate = far_child.find_nearest_texture(
                color, depth + 1, best_texture, best_texture_score
            )
            candidate_score = candidate[0].calculate_score(color)
            if candidate_score < best_texture_score:
                best_texture = candidate
                best_texture_score = candidate_score

        if best_texture is None:
            raise ValueError("No blocks found")

        return best_texture


TEXTURE_TREE = TextureNode.build_texture_tree(TEXTURES_BLOCK_INDEX_MAPPING, 0)
