"""
播客引擎测试 / Podcast Engine Tests

测试PodcastEngine的核心功能。
Tests for PodcastEngine core functionality.
"""

import os
import tempfile
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from neuralcast.config import PodcastConfig
from neuralcast.engine import PodcastEngine
from neuralcast.parser import Segment, SegmentType
from neuralcast.chapter import ChapterManager
from neuralcast.templates import TemplateManager


class TestPodcastEngine:
    """播客引擎测试类 / Podcast engine test class"""

    def setup_method(self):
        """测试前准备 / Setup before tests"""
        self.config = PodcastConfig(
            input_source="测试内容",
            output_path="test_output.mp3",
            template_name="solo",
            backend="edge",
            language="zh",
        )
        self.engine = PodcastEngine(self.config)

    def test_engine_initialization(self):
        """测试引擎初始化 / Test engine initialization"""
        assert self.engine.config is not None
        assert self.engine.parser is not None
        assert self.engine.speaker_manager is not None
        assert self.engine.template_manager is not None
        assert self.engine.audio_mixer is not None
        assert self.engine.chapter_manager is not None

    def test_engine_initialization_no_config(self):
        """测试无配置初始化 / Test initialization without config"""
        engine = PodcastEngine()
        assert engine.config is None

    def test_parse_content_text(self):
        """测试解析文本内容 / Test parsing text content"""
        segments = self.engine._parse_content("这是一段测试内容。")
        assert len(segments) >= 1
        assert segments[0].text == "这是一段测试内容。"

    def test_parse_content_empty(self):
        """测试解析空内容 / Test parsing empty content"""
        segments = self.engine._parse_content("")
        assert segments == []

    def test_assign_speakers_solo(self):
        """测试单人模板说话人分配 / Test speaker assignment for solo template"""
        segments = [
            Segment(text="标题", type=SegmentType.HEADER, level=1, index=0),
            Segment(text="内容段落", type=SegmentType.PARAGRAPH, index=1),
            Segment(text="更多内容", type=SegmentType.PARAGRAPH, index=2),
        ]

        result = self.engine._assign_speakers(segments, "solo")

        for seg in result:
            assert seg.speaker == "host"

    def test_assign_speakers_interview(self):
        """测试访谈模板说话人分配 / Test speaker assignment for interview template"""
        segments = [
            Segment(text="标题", type=SegmentType.HEADER, level=1, index=0),
            Segment(text="内容段落", type=SegmentType.PARAGRAPH, index=1),
            Segment(text="更多内容", type=SegmentType.PARAGRAPH, index=2),
            Segment(text="列表项", type=SegmentType.LIST, index=3),
        ]

        result = self.engine._assign_speakers(segments, "interview")

        # 标题应由主持人朗读 / Headers should be read by host
        assert result[0].speaker == "host"
        # 所有段落都应有说话人 / All segments should have speakers
        for seg in result:
            assert seg.speaker is not None

    def test_assign_speakers_story(self):
        """测试故事模板说话人分配 / Test speaker assignment for story template"""
        segments = [
            Segment(text="标题", type=SegmentType.HEADER, level=1, index=0),
            Segment(text="故事内容", type=SegmentType.PARAGRAPH, index=1),
        ]

        result = self.engine._assign_speakers(segments, "story")

        for seg in result:
            assert seg.speaker == "narrator"

    def test_set_progress_callback(self):
        """测试设置进度回调 / Test setting progress callback"""
        callback = MagicMock()
        self.engine.set_progress_callback(callback)
        self.engine._report_progress("test", 1, 10)
        callback.assert_called_once_with("test", 1, 10)

    def test_report_progress_no_callback(self):
        """测试无回调时的进度报告 / Test progress report without callback"""
        # 不应抛出异常 / Should not raise exception
        self.engine._report_progress("test", 1, 10)

    def test_generate_no_config_raises(self):
        """测试无配置时生成报错 / Test generate raises without config"""
        engine = PodcastEngine()
        with pytest.raises(ValueError, match="配置"):
            import asyncio
            asyncio.run(engine.generate())

    def test_generate_invalid_config_raises(self):
        """测试无效配置时生成报错 / Test generate raises with invalid config"""
        config = PodcastConfig(speed=5.0)  # 无效语速 / Invalid speed
        engine = PodcastEngine(config)
        with pytest.raises(ValueError, match="配置错误"):
            import asyncio
            asyncio.run(engine.generate(config))

    def test_cleanup_temp_files(self):
        """测试临时文件清理 / Test temporary file cleanup"""
        # 创建临时文件 / Create temp files
        fd1, path1 = tempfile.mkstemp()
        fd2, path2 = tempfile.mkstemp()
        os.close(fd1)
        os.close(fd2)

        self.engine._temp_files = [path1, path2]
        self.engine._cleanup_temp_files()

        assert not os.path.exists(path1)
        assert not os.path.exists(path2)
        assert len(self.engine._temp_files) == 0


class TestPodcastConfig:
    """播客配置测试类 / Podcast config test class"""

    def test_default_config(self):
        """测试默认配置 / Test default config"""
        config = PodcastConfig()
        assert config.speed == 1.0
        assert config.pitch == 0
        assert config.bgm_volume == 0.15
        assert config.backend == "edge"
        assert config.language == "zh"
        assert config.output_format == "mp3"
        assert config.template_name == "interview"

    def test_validate_valid_config(self):
        """测试验证有效配置 / Test validating valid config"""
        config = PodcastConfig()
        errors = config.validate()
        assert errors == []

    def test_validate_invalid_speed(self):
        """测试验证无效语速 / Test validating invalid speed"""
        config = PodcastConfig(speed=3.0)
        errors = config.validate()
        assert len(errors) > 0
        assert any("语速" in e for e in errors)

    def test_validate_invalid_pitch(self):
        """测试验证无效音调 / Test validating invalid pitch"""
        config = PodcastConfig(pitch=50)
        errors = config.validate()
        assert len(errors) > 0
        assert any("音调" in e for e in errors)

    def test_validate_invalid_bgm_volume(self):
        """测试验证无效背景音量 / Test validating invalid BGM volume"""
        config = PodcastConfig(bgm_volume=2.0)
        errors = config.validate()
        assert len(errors) > 0
        assert any("背景音量" in e for e in errors)

    def test_validate_invalid_format(self):
        """测试验证无效格式 / Test validating invalid format"""
        config = PodcastConfig(output_format="flac")
        errors = config.validate()
        assert len(errors) > 0
        assert any("输出格式" in e for e in errors)

    def test_validate_invalid_backend(self):
        """测试验证无效后端 / Test validating invalid backend"""
        config = PodcastConfig(backend="invalid")
        errors = config.validate()
        assert len(errors) > 0

    def test_validate_invalid_language(self):
        """测试验证无效语言 / Test validating invalid language"""
        config = PodcastConfig(language="fr")
        errors = config.validate()
        assert len(errors) > 0

    def test_parse_voice_mapping(self):
        """测试解析声音映射 / Test parsing voice mapping"""
        mapping = PodcastConfig._parse_voice_mapping(
            "host:zh-CN-YunxiNeural,guest:zh-CN-XiaoyiNeural"
        )
        assert mapping["host"] == "zh-CN-YunxiNeural"
        assert mapping["guest"] == "zh-CN-XiaoyiNeural"

    def test_save_and_load_config(self):
        """测试保存和加载配置 / Test saving and loading config"""
        config = PodcastConfig(
            template_name="story",
            speed=1.2,
            language="en",
        )

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            temp_path = f.name

        try:
            config.save_config(temp_path)
            loaded = PodcastConfig.load_config(temp_path)

            assert loaded.template_name == "story"
            assert loaded.speed == 1.2
            assert loaded.language == "en"
        finally:
            os.unlink(temp_path)

    def test_load_config_not_found(self):
        """测试加载不存在的配置 / Test loading non-existent config"""
        with pytest.raises(FileNotFoundError):
            PodcastConfig.load_config("/nonexistent/config.json")

    def test_config_repr(self):
        """测试配置字符串表示 / Test config string representation"""
        config = PodcastConfig(template_name="interview")
        repr_str = repr(config)
        assert "interview" in repr_str
        assert "edge" in repr_str


class TestChapterManager:
    """章节管理器测试类 / Chapter manager test class"""

    def setup_method(self):
        """测试前准备 / Setup before tests"""
        self.manager = ChapterManager()

    def test_add_chapter(self):
        """测试添加章节 / Test adding chapter"""
        chapter = self.manager.add_chapter("开场", 0)
        assert chapter.title == "开场"
        assert chapter.start_time == 0
        assert chapter.index == 0
        assert self.manager.count == 1

    def test_add_multiple_chapters(self):
        """测试添加多个章节 / Test adding multiple chapters"""
        self.manager.add_chapter("开场", 0)
        self.manager.add_chapter("第一部分", 30000)
        self.manager.add_chapter("第二部分", 60000)

        assert self.manager.count == 3

    def test_remove_chapter(self):
        """测试移除章节 / Test removing chapter"""
        self.manager.add_chapter("开场", 0)
        self.manager.add_chapter("第一部分", 30000)

        result = self.manager.remove_chapter(0)
        assert result is True
        assert self.manager.count == 1
        # 重新编号后索引应为0 / After re-indexing, index should be 0
        assert self.manager.chapters[0].index == 0

    def test_remove_invalid_chapter(self):
        """测试移除无效章节 / Test removing invalid chapter"""
        result = self.manager.remove_chapter(99)
        assert result is False

    def test_clear_chapters(self):
        """测试清空章节 / Test clearing chapters"""
        self.manager.add_chapter("开场", 0)
        self.manager.add_chapter("第一部分", 30000)
        self.manager.clear()
        assert self.manager.count == 0

    def test_export_chapters_json(self):
        """测试导出JSON章节 / Test exporting JSON chapters"""
        self.manager.add_chapter("开场", 0)
        self.manager.add_chapter("第一部分", 30000)

        json_str = self.manager.export_chapters("json")
        assert "开场" in json_str
        assert "第一部分" in json_str

    def test_export_chapters_csv(self):
        """测试导出CSV章节 / Test exporting CSV chapters"""
        self.manager.add_chapter("开场", 0)
        self.manager.add_chapter("第一部分", 30000)

        csv_str = self.manager.export_chapters("csv")
        assert "开场" in csv_str
        assert "Chapter" in csv_str

    def test_export_chapters_empty(self):
        """测试导出空章节 / Test exporting empty chapters"""
        result = self.manager.export_chapters("json")
        assert result == ""

    def test_export_chapters_invalid_format(self):
        """测试导出无效格式 / Test exporting invalid format"""
        with pytest.raises(ValueError):
            self.manager.export_chapters("invalid_format")

    def test_generate_chapters_from_segments(self):
        """测试从段落生成章节 / Test generating chapters from segments"""
        segments = [
            Segment(text="总标题", type=SegmentType.HEADER, level=1, index=0),
            Segment(text="正文内容", type=SegmentType.PARAGRAPH, index=1),
            Segment(text="第一部分", type=SegmentType.HEADER, level=2, index=2),
            Segment(text="更多内容", type=SegmentType.PARAGRAPH, index=3),
            Segment(text="第二部分", type=SegmentType.HEADER, level=2, index=4),
        ]

        chapters = self.manager.generate_chapters_from_segments(segments)
        assert len(chapters) == 2
        assert chapters[0].title == "第一部分"
        assert chapters[1].title == "第二部分"

    def test_get_chapter_at_time(self):
        """测试获取指定时间章节 / Test getting chapter at time"""
        self.manager.add_chapter("开场", 0, 30000)
        self.manager.add_chapter("第一部分", 30000, 60000)

        chapter = self.manager.get_chapter_at_time(15000)
        assert chapter is not None
        assert chapter.title == "开场"

        chapter = self.manager.get_chapter_at_time(45000)
        assert chapter is not None
        assert chapter.title == "第一部分"

    def test_save_and_load_chapters(self):
        """测试保存和加载章节 / Test saving and loading chapters"""
        self.manager.add_chapter("开场", 0, 30000)
        self.manager.add_chapter("第一部分", 30000, 60000)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            temp_path = f.name

        try:
            self.manager.save_chapters(temp_path, "json")

            new_manager = ChapterManager()
            new_manager.load_chapters(temp_path, "json")

            assert new_manager.count == 2
            assert new_manager.chapters[0].title == "开场"
        finally:
            os.unlink(temp_path)

    def test_chapter_manager_len(self):
        """测试章节管理器长度 / Test chapter manager length"""
        assert len(self.manager) == 0
        self.manager.add_chapter("开场", 0)
        assert len(self.manager) == 1

    def test_chapter_manager_iter(self):
        """测试章节管理器迭代 / Test chapter manager iteration"""
        self.manager.add_chapter("开场", 0)
        self.manager.add_chapter("第一部分", 30000)

        titles = [ch.title for ch in self.manager]
        assert titles == ["开场", "第一部分"]


class TestTemplateManager:
    """模板管理器测试类 / Template manager test class"""

    def setup_method(self):
        """测试前准备 / Setup before tests"""
        self.manager = TemplateManager()

    def test_get_template_interview(self):
        """测试获取访谈模板 / Test getting interview template"""
        template = self.manager.get_template("interview")
        assert template is not None
        assert template.name == "interview"
        assert "host" in template.roles
        assert "guest" in template.roles

    def test_get_template_not_found(self):
        """测试获取不存在的模板 / Test getting non-existent template"""
        template = self.manager.get_template("nonexistent")
        assert template is None

    def test_list_templates(self):
        """测试列出所有模板 / Test listing all templates"""
        templates = self.manager.list_templates()
        assert len(templates) == 5

        names = [t.name for t in templates]
        assert "interview" in names
        assert "story" in names
        assert "news" in names
        assert "tech" in names
        assert "solo" in names

    def test_get_template_names(self):
        """测试获取模板名称列表 / Test getting template name list"""
        names = self.manager.get_template_names()
        assert len(names) == 5

    def test_assign_speaker_interview(self):
        """测试访谈模板说话人分配 / Test interview template speaker assignment"""
        # header应由host朗读 / header should be read by host
        speaker = self.manager.assign_speaker("interview", "header", 0)
        assert speaker == "host"

    def test_assign_speaker_solo(self):
        """测试单人模板说话人分配 / Test solo template speaker assignment"""
        speaker = self.manager.assign_speaker("solo", "paragraph", 0)
        assert speaker == "host"

    def test_assign_speaker_alternate(self):
        """测试交替说话人分配 / Test alternate speaker assignment"""
        speakers = []
        for i in range(4):
            speaker = self.manager.assign_speaker("interview", "paragraph", i)
            speakers.append(speaker)

        # 应在host和guest之间交替 / Should alternate between host and guest
        assert speakers[0] != speakers[1]

    def test_add_custom_template(self):
        """测试添加自定义模板 / Test adding custom template"""
        from neuralcast.templates import PodcastTemplate

        custom = PodcastTemplate(
            name="custom",
            display_name="自定义模板",
            roles=["host"],
        )
        self.manager.add_template(custom)

        template = self.manager.get_template("custom")
        assert template is not None
        assert template.display_name == "自定义模板"

    def test_remove_template(self):
        """测试移除模板 / Test removing template"""
        result = self.manager.remove_template("interview")
        assert result is True
        assert self.manager.get_template("interview") is None

    def test_remove_nonexistent_template(self):
        """测试移除不存在的模板 / Test removing non-existent template"""
        result = self.manager.remove_template("nonexistent")
        assert result is False

    def test_template_manager_len(self):
        """测试模板管理器长度 / Test template manager length"""
        assert len(self.manager) == 5

    def test_get_transition(self):
        """测试获取过渡语 / Test getting transition"""
        template = self.manager.get_template("interview")
        transition = template.get_transition()
        assert transition is not None
        assert transition.text != ""

    def test_template_has_opening_and_closing(self):
        """测试模板有开场白和结束语 / Test template has opening and closing"""
        for template in self.manager.list_templates():
            assert template.opening is not None
            assert template.closing is not None
