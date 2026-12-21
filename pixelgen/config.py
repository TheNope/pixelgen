from dataclasses import dataclass, field
from enum import Enum
import json
from typing import Any

from pixelgen.common.blocks import BlockCategory, Difficulty, Direction, Luminous, Powered


def get_config(filename: str | None = "config.json") -> "ProgramConfig":
    return ProgramConfig.load(filename) # type: ignore


class ConfigError(Exception): ...


@dataclass
class Config:
    @staticmethod
    def _validate_field(
        name: str,
        config_dict: dict[str, Any],
        content_type: type,
        options: list[Any] | None = None,
    ):
        content = config_dict.get(name)
        
        if content is None:
            raise ConfigError(f'Config field "{name}" is missing')
        
        if not isinstance(content, content_type):
            raise ConfigError(
                f'Config field "{name}" has type {type(content).__name__} but should be of type {content_type.__name__}'
            )
        
        if options:
            if content not in options:
                raise ConfigError(
                    f'Value of config field "{name}" is "{content}" but should be one of {options}'
                )

        return

    @staticmethod
    def _validate_enum_field(
        name: str,
        config_dict: dict[str, Any],
        options: list[Any],
    ):
        content = config_dict.get(name)
        
        if content is None:
            raise ConfigError(f'Config field "{name}" is missing')
        
        if not isinstance(content, str):
            raise ConfigError(
                f'Config field "{name}" has type {type(content).__name__} but should be of type {str.__name__}'
            )
        
        if content.upper() not in options:
            raise ConfigError(
                f'Value of config field "{name}" is "{content}" but should be one of {options}'
            )

        return

    @staticmethod
    def _validate_enum_list_field(
        name: str,
        config_dict: dict[str, Any],
        options: list[Any],
    ):
        content = config_dict.get(name)
        
        if content is None:
            raise ConfigError(f'Config field "{name}" is missing')

        if not isinstance(content, list):
            raise ConfigError(
                f'Config field "{name}" should be a list'
            )

        for value in content:
            if not isinstance(value, str):
                raise ConfigError(
                    f'Config field "{name}" has type {type(value).__name__} but should be of type {str.__name__}'
                )
        
            if value.upper() not in options:
                raise ConfigError(
                    f'A value of config field "{name}" is "{value}" but should be one of {options}'
                )

        return

    @classmethod
    def validate(
        cls,
        config_dict: dict[str, Any],
    ):
        return

    @classmethod
    def load(
        cls,
        config_dict: dict[str, Any],
    ) -> "Config":
        cls.validate(config_dict)
        return cls(**config_dict)


@dataclass
class ProgramConfig(Config):
    entropy: bool = True
    entropy_weight: float = float(1)
    colordiff: bool = True
    colordiff_weight: float = float(1)
    luminous: Luminous = Luminous.EITHER
    powered: Powered = Powered.EITHER
    excluded_categories: list[BlockCategory] = field(default_factory=list)
    excluded_difficulties: list[Difficulty] = field(default_factory=list)
    allowed_directions: list[Direction] = field(default_factory=list)

    @classmethod
    def validate(
        cls,
        config_dict: dict[str, Any],
    ):
        cls._validate_field(
            name="entropy",
            config_dict=config_dict,
            content_type=type(cls.entropy),
        )

        cls._validate_field(
            name="colordiff",
            config_dict=config_dict,
            content_type=type(cls.colordiff),
        )

        cls._validate_enum_field(
            name="luminous",
            config_dict=config_dict,
            options=[e.name for e in Luminous]
        )

        cls._validate_enum_field(
            name="powered",
            config_dict=config_dict,
            options=[e.name for e in Powered]
        )

        cls._validate_enum_list_field(
            name="excluded_categories",
            config_dict=config_dict,
            options=[e.name for e in BlockCategory]
        )

        cls._validate_enum_list_field(
            name="excluded_difficulties",
            config_dict=config_dict,
            options=[e.name for e in Difficulty]
        )

        cls._validate_enum_list_field(
            name="allowed_directions",
            config_dict=config_dict,
            options=[e.name for e in Direction]
        )
        
    @classmethod
    def load(
        cls,
        filename: str,
    ) -> "Config":
        with open(filename, "rt") as config_file:
            config_dict = json.loads(config_file.read())
        
        cls.validate(config_dict)

        return cls(
            entropy=config_dict.get("entropy"),
            colordiff=config_dict.get("colordiff"),
            luminous=Luminous[config_dict.get("luminous", "either").upper()],
            powered=Powered[config_dict.get("powered", "either").upper()],
            excluded_categories=[BlockCategory[excluded_category.upper()] for excluded_category in config_dict.get("excluded_categories", [])],
            excluded_difficulties=[Difficulty[excluded_difficulty.upper()] for excluded_difficulty in config_dict.get("excluded_difficulties", [])],
            allowed_directions=[Direction[allowed_direction.upper()] for allowed_direction in config_dict.get("allowed_directions", [])],
        )
