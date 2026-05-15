"""
配置管理模块 / Configuration Management Module

管理播客生成的所有配置参数，支持从CLI参数、配置文件创建配置。
Manages all configuration parameters for podcast generation,
supporting creation from CLI arguments and config files.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class PodcastConfig:
    """播客生成配置 / Podcast generation configuration

    包含所有播客生成过程中需要的参数。
    Contains all parameters needed during podcast generation.

    Attributes:
        input_source: 输入源（文件路径、文本内容或URL）
        output_path: 输出文件路径
        voice_mapping: 说话人声音映射字典
        template_name: 播客模板名称
        bgm_path: 背景音乐文件路径
        bgm_volume: 背景音乐音量（0.0-1.0）
        speed: 语速（0.5-2.0）
        pitch: 音调调整（-20到20）
        output_format: 输出音频格式
        enable_chapters: 是否启用章节标记
        backend: TTS后端选择
        language: 语言设置
        no_color: 是否禁用彩色输出
    """

    # 输入输出 / Input & Output
    input_source: str = ""
    output_path: str = "output.mp3"

    # 说话人配置 / Speaker configuration
    voice_mapping: Dict[str, str] = field(default_factory=dict)
    template_name: str = "interview"

    # 背景音乐 / Background music
    bgm_path: Optional[str] = None
    bgm_volume: float = 0.15

    # 语音参数 / Voice parameters
    speed: float = 1.0
    pitch: int = 0

    # 输出设置 / Output settings
    output_format: str = "mp3"
    enable_chapters: bool = False

    # 引擎设置 / Engine settings
    backend: str = "edge"
    language: str = "zh"
    no_color: bool = False

    # 高级设置 / Advanced settings
    max_segment_length: int = 5000
    silence_duration: int = 800  # 段落间静音时长（毫秒）
    chapter_silence: int = 1500  # 章节间静音时长（毫秒）

    def validate(self) -> List[str]:
        """验证配置参数是否合法 / Validate configuration parameters

        Returns:
            错误消息列表，空列表表示验证通过
            List of error messages, empty list means validation passed
        """
        errors: List[str] = []

        # 验证语速 / Validate speed
        if not 0.5 <= self.speed <= 2.0:
            errors.append(f"语速必须在0.5-2.0之间，当前值: {self.speed}")

        # 验证音调 / Validate pitch
        if not -20 <= self.pitch <= 20:
            errors.append(f"音调必须在-20到20之间，当前值: {self.pitch}")

        # 验证背景音量 / Validate BGM volume
        if not 0.0 <= self.bgm_volume <= 1.0:
            errors.append(f"背景音量必须在0.0-1.0之间，当前值: {self.bgm_volume}")

        # 验证输出格式 / Validate output format
        valid_formats = {"mp3", "wav", "ogg"}
        if self.output_format not in valid_formats:
            errors.append(
                f"不支持的输出格式: {self.output_format}，"
                f"支持: {', '.join(valid_formats)}"
            )

        # 验证TTS后端 / Validate TTS backend
        valid_backends = {"edge", "pyttsx3"}
        if self.backend not in valid_backends:
            errors.append(
                f"不支持的TTS后端: {self.backend}，"
                f"支持: {', '.join(valid_backends)}"
            )

        # 验证语言 / Validate language
        valid_languages = {"zh", "en", "ja", "ko"}
        if self.language not in valid_languages:
            errors.append(
                f"不支持的语言: {self.language}，"
                f"支持: {', '.join(valid_languages)}"
            )

        # 验证模板 / Validate template
        valid_templates = {"interview", "story", "news", "tech", "solo"}
        if self.template_name not in valid_templates:
            errors.append(
                f"不支持的模板: {self.template_name}，"
                f"支持: {', '.join(valid_templates)}"
            )

        # 验证背景音乐文件 / Validate BGM file
        if self.bgm_path and not os.path.isfile(self.bgm_path):
            errors.append(f"背景音乐文件不存在: {self.bgm_path}")

        return errors

    @classmethod
    def from_args(cls, args: Any) -> "PodcastConfig":
        """从CLI参数创建配置 / Create configuration from CLI arguments

        Args:
            args: argparse解析后的参数对象

        Returns:
            PodcastConfig实例
        """
        # 解析声音映射 / Parse voice mapping
        voice_mapping: Dict[str, str] = {}
        if hasattr(args, "voices") and args.voices:
            voice_mapping = cls._parse_voice_mapping(args.voices)

        return cls(
            input_source=args.input if hasattr(args, "input") else "",
            output_path=args.output if hasattr(args, "output") else "output.mp3",
            voice_mapping=voice_mapping,
            template_name=args.template if hasattr(args, "template") else "interview",
            bgm_path=args.bgm if hasattr(args, "bgm") else None,
            bgm_volume=args.bgm_volume if hasattr(args, "bgm_volume") else 0.15,
            speed=args.speed if hasattr(args, "speed") else 1.0,
            pitch=args.pitch if hasattr(args, "pitch") else 0,
            output_format=args.format if hasattr(args, "format") else "mp3",
            enable_chapters=args.chapters if hasattr(args, "chapters") else False,
            backend=args.backend if hasattr(args, "backend") else "edge",
            language=args.language if hasattr(args, "language") else "zh",
            no_color=args.no_color if hasattr(args, "no_color") else False,
        )

    @classmethod
    def load_config(cls, config_path: str) -> "PodcastConfig":
        """从JSON配置文件加载配置 / Load configuration from JSON config file

        Args:
            config_path: 配置文件路径

        Returns:
            PodcastConfig实例

        Raises:
            FileNotFoundError: 配置文件不存在
            json.JSONDecodeError: 配置文件格式错误
        """
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        with open(path, "r", encoding="utf-8") as f:
            data: Dict[str, Any] = json.load(f)

        return cls(
            input_source=data.get("input_source", ""),
            output_path=data.get("output_path", "output.mp3"),
            voice_mapping=data.get("voice_mapping", {}),
            template_name=data.get("template_name", "interview"),
            bgm_path=data.get("bgm_path"),
            bgm_volume=data.get("bgm_volume", 0.15),
            speed=data.get("speed", 1.0),
            pitch=data.get("pitch", 0),
            output_format=data.get("output_format", "mp3"),
            enable_chapters=data.get("enable_chapters", False),
            backend=data.get("backend", "edge"),
            language=data.get("language", "zh"),
            no_color=data.get("no_color", False),
            max_segment_length=data.get("max_segment_length", 5000),
            silence_duration=data.get("silence_duration", 800),
            chapter_silence=data.get("chapter_silence", 1500),
        )

    def save_config(self, config_path: str) -> None:
        """保存配置到JSON文件 / Save configuration to JSON file

        Args:
            config_path: 配置文件保存路径
        """
        data = {
            "input_source": self.input_source,
            "output_path": self.output_path,
            "voice_mapping": self.voice_mapping,
            "template_name": self.template_name,
            "bgm_path": self.bgm_path,
            "bgm_volume": self.bgm_volume,
            "speed": self.speed,
            "pitch": self.pitch,
            "output_format": self.output_format,
            "enable_chapters": self.enable_chapters,
            "backend": self.backend,
            "language": self.language,
            "no_color": self.no_color,
            "max_segment_length": self.max_segment_length,
            "silence_duration": self.silence_duration,
            "chapter_silence": self.chapter_silence,
        }

        path = Path(config_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _parse_voice_mapping(mapping_str: str) -> Dict[str, str]:
        """解析声音映射字符串 / Parse voice mapping string

        格式: "role1:voice1,role2:voice2"
        Format: "role1:voice1,role2:voice2"

        Args:
            mapping_str: 声音映射字符串

        Returns:
            角色到声音的映射字典
            Dictionary mapping roles to voices
        """
        mapping: Dict[str, str] = {}
        if not mapping_str:
            return mapping

        for pair in mapping_str.split(","):
            pair = pair.strip()
            if ":" in pair:
                role, voice = pair.split(":", 1)
                mapping[role.strip()] = voice.strip()

        return mapping

    def __repr__(self) -> str:
        """返回配置的字符串表示 / Return string representation of config"""
        return (
            f"PodcastConfig("
            f"template={self.template_name}, "
            f"backend={self.backend}, "
            f"language={self.language}, "
            f"format={self.output_format})"
        )
