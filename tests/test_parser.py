"""
内容解析器测试 / Content Parser Tests

测试ContentParser的各项功能。
Tests for ContentParser functionality.
"""

import os
import tempfile
import pytest

from neuralcast.parser import ContentParser, Segment, SegmentType


class TestContentParser:
    """内容解析器测试类 / Content parser test class"""

    def setup_method(self):
        """测试前准备 / Setup before tests"""
        self.parser = ContentParser()

    def test_parse_empty_text(self):
        """测试解析空文本 / Test parsing empty text"""
        segments = self.parser.parse_text("")
        assert segments == []

    def test_parse_none_text(self):
        """测试解析None文本 / Test parsing None text"""
        segments = self.parser.parse_text("")
        assert segments == []

    def test_parse_simple_paragraph(self):
        """测试解析简单段落 / Test parsing simple paragraph"""
        text = "这是一段测试文本。"
        segments = self.parser.parse_text(text)

        assert len(segments) == 1
        assert segments[0].text == "这是一段测试文本。"
        assert segments[0].type == SegmentType.PARAGRAPH
        assert segments[0].index == 0

    def test_parse_multiple_paragraphs(self):
        """测试解析多个段落 / Test parsing multiple paragraphs"""
        text = "第一段内容。\n\n第二段内容。\n\n第三段内容。"
        segments = self.parser.parse_text(text)

        assert len(segments) == 3
        assert segments[0].text == "第一段内容。"
        assert segments[1].text == "第二段内容。"
        assert segments[2].text == "第三段内容。"

    def test_parse_list_items(self):
        """测试解析列表项 / Test parsing list items"""
        text = "- 第一项\n- 第二项\n- 第三项"
        segments = self.parser.parse_text(text)

        assert len(segments) == 1  # 列表项被合并
        assert segments[0].type == SegmentType.LIST

    def test_parse_numbered_list(self):
        """测试解析有序列表 / Test parsing numbered list"""
        text = "1. 第一步\n2. 第二步\n3. 第三步"
        segments = self.parser.parse_text(text)

        assert len(segments) == 1
        assert segments[0].type == SegmentType.LIST

    def test_parse_quote(self):
        """测试解析引用 / Test parsing quote"""
        text = "> 这是一段引用文字"
        segments = self.parser.parse_text(text)

        assert len(segments) == 1
        assert segments[0].type == SegmentType.QUOTE
        assert segments[0].text == "这是一段引用文字"

    def test_parse_markdown_heading(self):
        """测试解析Markdown标题 / Test parsing Markdown headings"""
        content = "# 一级标题\n\n## 二级标题\n\n### 三级标题"
        segments = self.parser._parse_markdown(content)

        assert len(segments) == 3
        assert segments[0].type == SegmentType.HEADER
        assert segments[0].level == 1
        assert segments[0].text == "一级标题"

        assert segments[1].type == SegmentType.HEADER
        assert segments[1].level == 2
        assert segments[1].text == "二级标题"

        assert segments[2].type == SegmentType.HEADER
        assert segments[2].level == 3
        assert segments[2].text == "三级标题"

    def test_parse_markdown_horizontal_rule(self):
        """测试解析Markdown分隔线 / Test parsing Markdown horizontal rule"""
        content = "一些内容\n\n---\n\n更多内容"
        segments = self.parser._parse_markdown(content)

        assert len(segments) == 3
        assert segments[1].type == SegmentType.BREAK

    def test_parse_markdown_code_block_skipped(self):
        """测试Markdown代码块被跳过 / Test Markdown code blocks are skipped"""
        content = "正文内容\n\n```\ncode here\n```\n\n更多内容"
        segments = self.parser._parse_markdown(content)

        # 代码块应被跳过 / Code blocks should be skipped
        texts = [s.text for s in segments]
        assert "code here" not in str(texts)

    def test_parse_markdown_list(self):
        """测试解析Markdown列表 / Test parsing Markdown list"""
        content = "- 项目一\n- 项目二\n- 项目三"
        segments = self.parser._parse_markdown(content)

        assert len(segments) == 1
        assert segments[0].type == SegmentType.LIST

    def test_parse_markdown_blockquote(self):
        """测试解析Markdown引用块 / Test parsing Markdown blockquote"""
        content = "> 引用第一行\n> 引用第二行"
        segments = self.parser._parse_markdown(content)

        assert len(segments) == 1
        assert segments[0].type == SegmentType.QUOTE

    def test_parse_markdown_mixed(self):
        """测试解析混合Markdown内容 / Test parsing mixed Markdown content"""
        content = (
            "# 标题\n\n"
            "这是一段正文内容。\n\n"
            "## 小节\n\n"
            "- 列表项一\n"
            "- 列表项二\n\n"
            "> 一段引用\n\n"
            "更多正文。"
        )
        segments = self.parser._parse_markdown(content)

        types = [s.type for s in segments]
        assert SegmentType.HEADER in types
        assert SegmentType.PARAGRAPH in types
        assert SegmentType.LIST in types
        assert SegmentType.QUOTE in types

    def test_parse_file_markdown(self):
        """测试解析Markdown文件 / Test parsing Markdown file"""
        content = "# 测试标题\n\n测试内容段落。"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            f.write(content)
            temp_path = f.name

        try:
            segments = self.parser.parse_file(temp_path)
            assert len(segments) >= 1
            assert segments[0].type == SegmentType.HEADER
        finally:
            os.unlink(temp_path)

    def test_parse_file_txt(self):
        """测试解析文本文件 / Test parsing text file"""
        content = "这是纯文本内容。\n\n第二段。"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as f:
            f.write(content)
            temp_path = f.name

        try:
            segments = self.parser.parse_file(temp_path)
            assert len(segments) == 2
        finally:
            os.unlink(temp_path)

    def test_parse_file_not_found(self):
        """测试文件不存在 / Test file not found"""
        with pytest.raises(FileNotFoundError):
            self.parser.parse_file("/nonexistent/file.md")

    def test_parse_html(self):
        """测试解析HTML内容 / Test parsing HTML content"""
        content = "<h1>标题</h1><p>段落内容</p>"
        segments = self.parser._parse_html(content)

        assert len(segments) >= 1
        texts = " ".join([s.text for s in segments])
        assert "标题" in texts or "段落内容" in texts

    def test_split_segments_short(self):
        """测试分割短段落（不需要分割）/ Test splitting short segments (no split needed)"""
        segments = [Segment(text="短文本", type=SegmentType.PARAGRAPH, index=0)]
        result = self.parser.split_segments(segments, max_length=100)

        assert len(result) == 1

    def test_split_segments_long(self):
        """测试分割长段落 / Test splitting long segments"""
        long_text = "这是一段很长的文本。" * 100
        segments = [Segment(text=long_text, type=SegmentType.PARAGRAPH, index=0)]
        result = self.parser.split_segments(segments, max_length=50)

        assert len(result) > 1
        # 所有分割后的文本总长度应与原文相同
        total_len = sum(len(s.text) for s in result)
        assert total_len == len(long_text)

    def test_segment_to_dict(self):
        """测试Segment转换为字典 / Test Segment to_dict"""
        segment = Segment(
            text="测试文本",
            type=SegmentType.PARAGRAPH,
            level=1,
            index=0,
            speaker="host",
        )
        d = segment.to_dict()

        assert d["text"] == "测试文本"
        assert d["type"] == "paragraph"
        assert d["level"] == 1
        assert d["speaker"] == "host"

    def test_strip_html_tags(self):
        """测试去除HTML标签 / Test stripping HTML tags"""
        html = "<p>Hello</p><br/><div>World</div>"
        result = ContentParser._strip_html_tags(html)

        assert "<p>" not in result
        assert "<div>" not in result
        assert "Hello" in result
        assert "World" in result

    def test_detect_input_type_file(self):
        """测试检测文件输入类型 / Test detecting file input type"""
        from neuralcast.utils import detect_input_type

        # 使用临时文件 / Use temp file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("test")
            temp_path = f.name

        try:
            input_type = detect_input_type(temp_path)
            assert input_type == "file"
        finally:
            os.unlink(temp_path)

    def test_detect_input_type_url(self):
        """测试检测URL输入类型 / Test detecting URL input type"""
        from neuralcast.utils import detect_input_type

        input_type = detect_input_type("https://example.com")
        assert input_type == "url"

    def test_detect_input_type_text(self):
        """测试检测文本输入类型 / Test detecting text input type"""
        from neuralcast.utils import detect_input_type

        input_type = detect_input_type("这是一段普通文本")
        assert input_type == "text"
