"""
说话人管理器测试 / Speaker Manager Tests

测试SpeakerManager的各项功能。
Tests for SpeakerManager functionality.
"""

import pytest

from neuralcast.speaker import SpeakerManager, VoiceInfo, SpeakerRole


class TestSpeakerManager:
    """说话人管理器测试类 / Speaker manager test class"""

    def setup_method(self):
        """测试前准备 / Setup before tests"""
        self.manager = SpeakerManager(language="zh")

    def test_get_voice_zh_host(self):
        """测试获取中文主持人声音 / Test getting Chinese host voice"""
        voice = self.manager.get_voice("zh", "host")
        assert voice == "zh-CN-YunxiNeural"

    def test_get_voice_zh_guest(self):
        """测试获取中文嘉宾声音 / Test getting Chinese guest voice"""
        voice = self.manager.get_voice("zh", "guest")
        assert voice == "zh-CN-XiaoyiNeural"

    def test_get_voice_zh_narrator(self):
        """测试获取中文旁白声音 / Test getting Chinese narrator voice"""
        voice = self.manager.get_voice("zh", "narrator")
        assert voice == "zh-CN-YunjianNeural"

    def test_get_voice_en_host(self):
        """测试获取英文主持人声音 / Test getting English host voice"""
        voice = self.manager.get_voice("en", "host")
        assert voice == "en-US-GuyNeural"

    def test_get_voice_ja_host(self):
        """测试获取日文主持人声音 / Test getting Japanese host voice"""
        voice = self.manager.get_voice("ja", "host")
        assert voice == "ja-JP-KeitaNeural"

    def test_get_voice_ko_host(self):
        """测试获取韩文主持人声音 / Test getting Korean host voice"""
        voice = self.manager.get_voice("ko", "host")
        assert voice == "ko-KR-InJoonNeural"

    def test_get_voice_unknown_language_fallback(self):
        """测试未知语言回退 / Test unknown language fallback"""
        voice = self.manager.get_voice("fr", "host")
        # 应回退到中文预设 / Should fallback to Chinese preset
        assert voice is not None

    def test_get_voice_unknown_role_fallback(self):
        """测试未知角色回退 / Test unknown role fallback"""
        voice = self.manager.get_voice("zh", "unknown_role")
        assert voice is not None

    def test_set_voice_mapping(self):
        """测试设置自定义声音映射 / Test setting custom voice mapping"""
        self.manager.set_voice_mapping({"host": "zh-CN-YunyangNeural"})
        voice = self.manager.get_voice("zh", "host")
        assert voice == "zh-CN-YunyangNeural"

    def test_parse_voice_mapping(self):
        """测试解析声音映射字符串 / Test parsing voice mapping string"""
        mapping = self.manager.parse_voice_mapping(
            "host:zh-CN-YunyangNeural,guest:zh-CN-XiaohanNeural"
        )
        assert mapping["host"] == "zh-CN-YunyangNeural"
        assert mapping["guest"] == "zh-CN-XiaohanNeural"

    def test_parse_voice_mapping_empty(self):
        """测试解析空声音映射 / Test parsing empty voice mapping"""
        mapping = self.manager.parse_voice_mapping("")
        assert mapping == {}

    def test_parse_voice_mapping_invalid(self):
        """测试解析无效声音映射 / Test parsing invalid voice mapping"""
        mapping = self.manager.parse_voice_mapping("invalid_format")
        assert mapping == {}

    def test_get_voice_info(self):
        """测试获取声音详细信息 / Test getting voice info"""
        info = self.manager.get_voice_info("zh-CN-YunxiNeural")
        assert info is not None
        assert info.name == "云希"
        assert info.gender == "male"
        assert info.role == "host"

    def test_get_voice_info_not_found(self):
        """测试获取不存在声音的信息 / Test getting info for non-existent voice"""
        info = self.manager.get_voice_info("non-existent-voice")
        assert info is None

    def test_list_preset_voices_zh(self):
        """测试列出中文预设声音 / Test listing Chinese preset voices"""
        voices = self.manager.list_preset_voices("zh")
        assert len(voices) > 0

        # 检查是否包含已知声音 / Check if known voices are included
        voice_ids = [v.id for v in voices]
        assert "zh-CN-YunxiNeural" in voice_ids
        assert "zh-CN-XiaoyiNeural" in voice_ids

    def test_list_preset_voices_all(self):
        """测试列出所有预设声音 / Test listing all preset voices"""
        voices = self.manager.list_preset_voices(None)
        assert len(voices) > 0

    def test_list_preset_voices_en(self):
        """测试列出英文预设声音 / Test listing English preset voices"""
        voices = self.manager.list_preset_voices("en")
        assert len(voices) > 0

        voice_ids = [v.id for v in voices]
        assert "en-US-GuyNeural" in voice_ids

    def test_get_speakers_for_template_interview(self):
        """测试获取访谈模板说话人 / Test getting interview template speakers"""
        roles = self.manager.get_speakers_for_template("interview")
        assert "host" in roles
        assert "guest" in roles

    def test_get_speakers_for_template_solo(self):
        """测试获取单人模板说话人 / Test getting solo template speakers"""
        roles = self.manager.get_speakers_for_template("solo")
        assert roles == ["host"]

    def test_get_speakers_for_template_news(self):
        """测试获取新闻模板说话人 / Test getting news template speakers"""
        roles = self.manager.get_speakers_for_template("news")
        assert "anchor" in roles
        assert "reporter" in roles

    def test_get_speakers_for_template_tech(self):
        """测试获取科技模板说话人 / Test getting tech template speakers"""
        roles = self.manager.get_speakers_for_template("tech")
        assert "host" in roles
        assert "expert" in roles

    def test_get_all_voices_for_language(self):
        """测试获取指定语言所有声音 / Test getting all voices for language"""
        voices = self.manager.get_all_voices_for_language("zh")
        assert len(voices) > 0
        assert "zh-CN-YunxiNeural" in voices

    def test_suggest_voice(self):
        """测试推荐声音 / Test suggesting voice"""
        voice = self.manager.suggest_voice("zh", "host", "male")
        assert voice is not None

    def test_suggest_voice_no_gender_preference(self):
        """测试无性别偏好的声音推荐 / Test voice suggestion without gender preference"""
        voice = self.manager.suggest_voice("zh", "host")
        assert voice is not None

    def test_voice_info_dataclass(self):
        """测试VoiceInfo数据类 / Test VoiceInfo dataclass"""
        info = VoiceInfo(
            id="test-voice",
            name="测试声音",
            language="zh-CN",
            gender="female",
            role="guest",
        )
        assert info.id == "test-voice"
        assert info.name == "测试声音"
        assert info.language == "zh-CN"
        assert info.gender == "female"
        assert info.role == "guest"

    def test_speaker_role_enum(self):
        """测试SpeakerRole枚举 / Test SpeakerRole enum"""
        assert SpeakerRole.HOST.value == "host"
        assert SpeakerRole.GUEST.value == "guest"
        assert SpeakerRole.NARRATOR.value == "narrator"
        assert SpeakerRole.EXPERT.value == "expert"
        assert SpeakerRole.ANCHOR.value == "anchor"
        assert SpeakerRole.REPORTER.value == "reporter"
