"""
多说话人管理模块 / Multi-Speaker Management Module

管理播客中的多个说话人角色，包括声音选择、角色分配和可用声音列表。
Manages multiple speaker roles in podcasts, including voice selection,
role assignment, and available voice listing.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple


class SpeakerRole(Enum):
    """说话人角色枚举 / Speaker role enumeration"""

    HOST = "host"  # 主持人 / Host
    GUEST = "guest"  # 嘉宾 / Guest
    NARRATOR = "narrator"  # 旁白 / Narrator
    EXPERT = "expert"  # 专家 / Expert
    ANCHOR = "anchor"  # 新闻主播 / News anchor
    REPORTER = "reporter"  # 记者 / Reporter


@dataclass
class VoiceInfo:
    """声音信息 / Voice information

    Attributes:
        id: 声音标识符
        name: 声音名称
        language: 语言代码
        gender: 性别（male/female/neutral）
        role: 推荐角色
    """

    id: str
    name: str
    language: str
    gender: str = "neutral"
    role: str = "narrator"


class SpeakerManager:
    """多说话人管理器 / Multi-speaker manager

    管理播客中的说话人角色和声音分配。
    Manages speaker roles and voice assignments in podcasts.

    内置多语言声音预设，支持自定义声音映射。
    Built-in multi-language voice presets, supports custom voice mapping.

    Examples:
        >>> manager = SpeakerManager()
        >>> voice = manager.get_voice("zh", "host")
        >>> print(voice)
        'zh-CN-YunxiNeural'
    """

    # 内置声音预设 / Built-in voice presets
    # 格式: {语言: {角色: 声音ID}}
    # Format: {language: {role: voice_id}}
    VOICE_PRESETS: Dict[str, Dict[str, str]] = {
        "zh": {
            "host": "zh-CN-YunxiNeural",
            "guest": "zh-CN-XiaoyiNeural",
            "narrator": "zh-CN-YunjianNeural",
            "expert": "zh-CN-YunyangNeural",
            "anchor": "zh-CN-XiaoxiaoNeural",
            "reporter": "zh-CN-YunxiNeural",
        },
        "en": {
            "host": "en-US-GuyNeural",
            "guest": "en-US-AriaNeural",
            "narrator": "en-US-DavisNeural",
            "expert": "en-US-JasonNeural",
            "anchor": "en-US-JennyNeural",
            "reporter": "en-US-DavisNeural",
        },
        "ja": {
            "host": "ja-JP-KeitaNeural",
            "guest": "ja-JP-NanamiNeural",
            "narrator": "ja-JP-DaichiNeural",
            "expert": "ja-JP-AoiNeural",
            "anchor": "ja-JP-NanamiNeural",
            "reporter": "ja-JP-KeitaNeural",
        },
        "ko": {
            "host": "ko-KR-InJoonNeural",
            "guest": "ko-KR-SunHiNeural",
            "narrator": "ko-KR-BongJinNeural",
            "expert": "ko-KR-TaeHyunNeural",
            "anchor": "ko-KR-SunHiNeural",
            "reporter": "ko-KR-InJoonNeural",
        },
    }

    # 声音详细信息 / Voice detail information
    VOICE_DETAILS: Dict[str, Dict[str, VoiceInfo]] = {
        "zh": {
            "zh-CN-YunxiNeural": VoiceInfo(
                id="zh-CN-YunxiNeural",
                name="云希",
                language="zh-CN",
                gender="male",
                role="host",
            ),
            "zh-CN-XiaoyiNeural": VoiceInfo(
                id="zh-CN-XiaoyiNeural",
                name="晓伊",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-YunjianNeural": VoiceInfo(
                id="zh-CN-YunjianNeural",
                name="云健",
                language="zh-CN",
                gender="male",
                role="narrator",
            ),
            "zh-CN-YunyangNeural": VoiceInfo(
                id="zh-CN-YunyangNeural",
                name="云扬",
                language="zh-CN",
                gender="male",
                role="expert",
            ),
            "zh-CN-XiaoxiaoNeural": VoiceInfo(
                id="zh-CN-XiaoxiaoNeural",
                name="晓晓",
                language="zh-CN",
                gender="female",
                role="anchor",
            ),
            "zh-CN-XiaohanNeural": VoiceInfo(
                id="zh-CN-XiaohanNeural",
                name="晓涵",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-XiaomoNeural": VoiceInfo(
                id="zh-CN-XiaomoNeural",
                name="晓墨",
                language="zh-CN",
                gender="female",
                role="narrator",
            ),
            "zh-CN-XiaoruiNeural": VoiceInfo(
                id="zh-CN-XiaoruiNeural",
                name="晓瑞",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-XiaoshuangNeural": VoiceInfo(
                id="zh-CN-XiaoshuangNeural",
                name="晓双",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-XiaoxuanNeural": VoiceInfo(
                id="zh-CN-XiaoxuanNeural",
                name="晓萱",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-XiaoyanNeural": VoiceInfo(
                id="zh-CN-XiaoyanNeural",
                name="晓颜",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-XiaozhenNeural": VoiceInfo(
                id="zh-CN-XiaozhenNeural",
                name="晓甄",
                language="zh-CN",
                gender="female",
                role="guest",
            ),
            "zh-CN-YunfengNeural": VoiceInfo(
                id="zh-CN-YunfengNeural",
                name="云枫",
                language="zh-CN",
                gender="male",
                role="narrator",
            ),
            "zh-CN-YunhaoNeural": VoiceInfo(
                id="zh-CN-YunhaoNeural",
                name="云皓",
                language="zh-CN",
                gender="male",
                role="host",
            ),
            "zh-CN-YunxiaNeural": VoiceInfo(
                id="zh-CN-YunxiaNeural",
                name="云夏",
                language="zh-CN",
                gender="male",
                role="narrator",
            ),
            "zh-CN-YunzeNeural": VoiceInfo(
                id="zh-CN-YunzeNeural",
                name="云泽",
                language="zh-CN",
                gender="male",
                role="expert",
            ),
        },
        "en": {
            "en-US-GuyNeural": VoiceInfo(
                id="en-US-GuyNeural",
                name="Guy",
                language="en-US",
                gender="male",
                role="host",
            ),
            "en-US-AriaNeural": VoiceInfo(
                id="en-US-AriaNeural",
                name="Aria",
                language="en-US",
                gender="female",
                role="guest",
            ),
            "en-US-DavisNeural": VoiceInfo(
                id="en-US-DavisNeural",
                name="Davis",
                language="en-US",
                gender="male",
                role="narrator",
            ),
            "en-US-JasonNeural": VoiceInfo(
                id="en-US-JasonNeural",
                name="Jason",
                language="en-US",
                gender="male",
                role="expert",
            ),
            "en-US-JennyNeural": VoiceInfo(
                id="en-US-JennyNeural",
                name="Jenny",
                language="en-US",
                gender="female",
                role="anchor",
            ),
            "en-US-NancyNeural": VoiceInfo(
                id="en-US-NancyNeural",
                name="Nancy",
                language="en-US",
                gender="female",
                role="guest",
            ),
            "en-US-RogerNeural": VoiceInfo(
                id="en-US-RogerNeural",
                name="Roger",
                language="en-US",
                gender="male",
                role="expert",
            ),
            "en-US-SaraNeural": VoiceInfo(
                id="en-US-SaraNeural",
                name="Sara",
                language="en-US",
                gender="female",
                role="narrator",
            ),
            "en-US-TonyNeural": VoiceInfo(
                id="en-US-TonyNeural",
                name="Tony",
                language="en-US",
                gender="male",
                role="host",
            ),
        },
        "ja": {
            "ja-JP-KeitaNeural": VoiceInfo(
                id="ja-JP-KeitaNeural",
                name="圭太",
                language="ja-JP",
                gender="male",
                role="host",
            ),
            "ja-JP-NanamiNeural": VoiceInfo(
                id="ja-JP-NanamiNeural",
                name="七海",
                language="ja-JP",
                gender="female",
                role="guest",
            ),
            "ja-JP-DaichiNeural": VoiceInfo(
                id="ja-JP-DaichiNeural",
                name="大地",
                language="ja-JP",
                gender="male",
                role="narrator",
            ),
            "ja-JP-AoiNeural": VoiceInfo(
                id="ja-JP-AoiNeural",
                name="葵",
                language="ja-JP",
                gender="female",
                role="expert",
            ),
        },
        "ko": {
            "ko-KR-InJoonNeural": VoiceInfo(
                id="ko-KR-InJoonNeural",
                name="인준",
                language="ko-KR",
                gender="male",
                role="host",
            ),
            "ko-KR-SunHiNeural": VoiceInfo(
                id="ko-KR-SunHiNeural",
                name="선히",
                language="ko-KR",
                gender="female",
                role="guest",
            ),
            "ko-KR-BongJinNeural": VoiceInfo(
                id="ko-KR-BongJinNeural",
                name="봉진",
                language="ko-KR",
                gender="male",
                role="narrator",
            ),
            "ko-KR-TaeHyunNeural": VoiceInfo(
                id="ko-KR-TaeHyunNeural",
                name="태현",
                language="ko-KR",
                gender="male",
                role="expert",
            ),
        },
    }

    def __init__(self, language: str = "zh"):
        """初始化说话人管理器 / Initialize speaker manager

        Args:
            language: 默认语言
        """
        self.language = language
        self._custom_mapping: Dict[str, str] = {}

    def get_voice(self, language: str, role: str) -> str:
        """获取指定角色对应的声音 / Get voice for specified role

        优先使用自定义映射，其次使用预设。
        Custom mapping takes priority, then presets.

        Args:
            language: 语言代码
            role: 角色名称

        Returns:
            声音标识符
            Voice identifier
        """
        # 检查自定义映射 / Check custom mapping
        if role in self._custom_mapping:
            return self._custom_mapping[role]

        # 使用预设 / Use preset
        lang_presets = self.VOICE_PRESETS.get(language, {})
        voice = lang_presets.get(role)

        if not voice:
            # 回退到中文预设 / Fallback to Chinese presets
            zh_presets = self.VOICE_PRESETS.get("zh", {})
            voice = zh_presets.get(role, "zh-CN-YunjianNeural")

        return voice

    def set_voice_mapping(self, mapping: Dict[str, str]) -> None:
        """设置自定义声音映射 / Set custom voice mapping

        Args:
            mapping: 角色-声音映射字典
        """
        self._custom_mapping.update(mapping)

    def parse_voice_mapping(self, mapping_str: str) -> Dict[str, str]:
        """解析声音映射字符串 / Parse voice mapping string

        格式: "role1:voice1,role2:voice2"
        Format: "role1:voice1,role2:voice2"

        Args:
            mapping_str: 声音映射字符串

        Returns:
            角色-声音映射字典
            Role-voice mapping dictionary
        """
        mapping: Dict[str, str] = {}
        if not mapping_str:
            return mapping

        for pair in mapping_str.split(","):
            pair = pair.strip()
            if ":" in pair:
                role, voice = pair.split(":", 1)
                role = role.strip()
                voice = voice.strip()
                if role and voice:
                    mapping[role] = voice
                    self._custom_mapping[role] = voice

        return mapping

    def get_voice_info(self, voice_id: str) -> Optional[VoiceInfo]:
        """获取声音详细信息 / Get detailed voice information

        Args:
            voice_id: 声音标识符

        Returns:
            声音信息，未找到则返回None
            Voice information, None if not found
        """
        for lang_voices in self.VOICE_DETAILS.values():
            if voice_id in lang_voices:
                return lang_voices[voice_id]
        return None

    def list_preset_voices(self, language: Optional[str] = None) -> List[VoiceInfo]:
        """列出预设声音 / List preset voices

        Args:
            language: 语言过滤（None表示全部）

        Returns:
            声音信息列表
            List of voice information
        """
        voices: List[VoiceInfo] = []

        if language:
            lang_voices = self.VOICE_DETAILS.get(language, {})
            voices.extend(lang_voices.values())
        else:
            for lang_voices in self.VOICE_DETAILS.values():
                voices.extend(lang_voices.values())

        return voices

    async def list_available_voices(self, language: Optional[str] = None) -> List[VoiceInfo]:
        """列出Edge TTS所有可用声音 / List all available Edge TTS voices

        从Edge TTS服务获取可用声音列表。
        Fetch available voice list from Edge TTS service.

        Args:
            language: 语言过滤（None表示全部）

        Returns:
            可用声音列表
            List of available voices
        """
        try:
            import edge_tts

            voices = await edge_tts.list_voices()
            voice_list: List[VoiceInfo] = []

            for v in voices:
                # 语言过滤 / Language filter
                if language:
                    lang_prefix = language.lower()
                    if not v["Locale"].lower().startswith(lang_prefix):
                        continue

                # 确定性别 / Determine gender
                gender = "neutral"
                if "Female" in v.get("Gender", ""):
                    gender = "female"
                elif "Male" in v.get("Gender", ""):
                    gender = "male"

                voice_info = VoiceInfo(
                    id=v["ShortName"],
                    name=v.get("FriendlyName", v["ShortName"]),
                    language=v["Locale"],
                    gender=gender,
                    role="narrator",
                )
                voice_list.append(voice_info)

            return voice_list

        except ImportError:
            # edge-tts未安装，返回预设列表 / edge-tts not installed, return presets
            return self.list_preset_voices(language)
        except Exception as e:
            # 网络错误等，返回预设列表 / Network error etc., return presets
            return self.list_preset_voices(language)

    def get_speakers_for_template(self, template_name: str) -> List[str]:
        """获取模板需要的说话人角色列表 / Get speaker roles needed for template

        Args:
            template_name: 模板名称

        Returns:
            角色名称列表
            List of role names
        """
        template_roles: Dict[str, List[str]] = {
            "interview": ["host", "guest"],
            "story": ["narrator"],
            "news": ["anchor", "reporter"],
            "tech": ["host", "expert"],
            "solo": ["host"],
        }

        return template_roles.get(template_name, ["host"])

    def get_all_voices_for_language(self, language: str) -> Dict[str, VoiceInfo]:
        """获取指定语言的所有预设声音 / Get all preset voices for a language

        Args:
            language: 语言代码

        Returns:
            声音ID到声音信息的映射
            Mapping of voice ID to voice info
        """
        return self.VOICE_DETAILS.get(language, {})

    def suggest_voice(self, language: str, role: str, gender: Optional[str] = None) -> str:
        """根据条件推荐声音 / Recommend voice based on conditions

        Args:
            language: 语言
            role: 角色
            gender: 偏好性别（None表示不限制）

        Returns:
            推荐的声音ID
            Recommended voice ID
        """
        # 优先使用预设 / Prefer preset
        preset_voice = self.get_voice(language, role)
        if preset_voice:
            voice_info = self.get_voice_info(preset_voice)
            if voice_info and (gender is None or voice_info.gender == gender):
                return preset_voice

        # 在同语言声音中搜索 / Search within same language voices
        lang_voices = self.get_all_voices_for_language(language)
        for voice_info in lang_voices.values():
            if voice_info.role == role:
                if gender is None or voice_info.gender == gender:
                    return voice_info.id

        # 回退到任何可用声音 / Fallback to any available voice
        if lang_voices:
            return next(iter(lang_voices)).id

        # 最终回退 / Ultimate fallback
        return "zh-CN-YunjianNeural"
