"""
内容解析器模块 / Content Parser Module

负责解析各种输入源（Markdown文件、纯文本、URL），
将其转换为结构化的播客段落列表。
Responsible for parsing various input sources (Markdown files, plain text, URLs)
and converting them into structured podcast segment lists.
"""

from __future__ import annotations

import os
import re
import urllib.request
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from neuralcast.utils import clean_text, detect_input_type, get_file_extension


class SegmentType(Enum):
    """段落类型枚举 / Segment type enumeration"""

    HEADER = "header"  # 标题 / Heading
    PARAGRAPH = "paragraph"  # 段落 / Paragraph
    LIST = "list"  # 列表项 / List item
    BREAK = "break"  # 分隔符 / Separator
    QUOTE = "quote"  # 引用 / Quote
    CODE = "code"  # 代码（通常跳过）/ Code (usually skipped)
    TABLE = "table"  # 表格 / Table


@dataclass
class Segment:
    """播客内容段落 / Podcast content segment

    表示播客中的一个内容单元，包含文本、类型和元数据。
    Represents a content unit in a podcast, containing text, type, and metadata.

    Attributes:
        text: 段落文本内容
        type: 段落类型
        level: 标题级别（1-6，仅对HEADER类型有效）
        index: 段落在列表中的索引
        metadata: 额外元数据
        speaker: 分配的说话人角色
    """

    text: str = ""
    type: SegmentType = SegmentType.PARAGRAPH
    level: int = 1
    index: int = 0
    metadata: dict = field(default_factory=dict)
    speaker: Optional[str] = None

    def __repr__(self) -> str:
        return (
            f"Segment(type={self.type.value}, "
            f"level={self.level}, "
            f"speaker={self.speaker}, "
            f"text={self.text[:50]}...)"
            if len(self.text) > 50
            else f"Segment(type={self.type.value}, level={self.level}, text={self.text})"
        )

    def to_dict(self) -> dict:
        """转换为字典 / Convert to dictionary"""
        return {
            "text": self.text,
            "type": self.type.value,
            "level": self.level,
            "index": self.index,
            "metadata": self.metadata,
            "speaker": self.speaker,
        }


class ContentParser:
    """内容解析器 / Content parser

    支持解析Markdown文件、纯文本和URL内容。
    Supports parsing Markdown files, plain text, and URL content.

    Examples:
        >>> parser = ContentParser()
        >>> segments = parser.parse_file("article.md")
        >>> for seg in segments:
        ...     print(f"[{seg.type.value}] {seg.text[:50]}")
    """

    def __init__(self, max_segment_length: int = 5000):
        """初始化内容解析器 / Initialize content parser

        Args:
            max_segment_length: 单个段落的最大字符数
        """
        self.max_segment_length = max_segment_length

    def parse(self, input_source: str) -> List[Segment]:
        """自动检测输入类型并解析 / Auto-detect input type and parse

        Args:
            input_source: 输入源（文件路径、URL或文本）

        Returns:
            解析后的段落列表
            Parsed segment list
        """
        input_type = detect_input_type(input_source)

        if input_type == "file":
            return self.parse_file(input_source)
        elif input_type == "url":
            return self.parse_url(input_source)
        else:
            return self.parse_text(input_source)

    def parse_file(self, file_path: str) -> List[Segment]:
        """解析文件内容 / Parse file content

        支持的文件格式: .md, .txt, .html, .markdown
        Supported formats: .md, .txt, .html, .markdown

        Args:
            file_path: 文件路径

        Returns:
            解析后的段落列表
            Parsed segment list

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 不支持的文件格式
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        ext = get_file_extension(file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if ext in {"md", "markdown"}:
            return self._parse_markdown(content)
        elif ext == "txt":
            return self.parse_text(content)
        elif ext == "html":
            return self._parse_html(content)
        else:
            # 默认尝试Markdown解析 / Default to Markdown parsing
            return self._parse_markdown(content)

    def parse_text(self, text: str) -> List[Segment]:
        """解析纯文本内容 / Parse plain text content

        将纯文本按段落分割为Segment列表。
        Split plain text into Segment list by paragraphs.

        Args:
            text: 纯文本内容

        Returns:
            解析后的段落列表
            Parsed segment list
        """
        if not text or not text.strip():
            return []

        text = clean_text(text)
        segments: List[Segment] = []

        # 按空行分割段落 / Split by blank lines
        paragraphs = re.split(r"\n\s*\n", text)

        index = 0
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # 检测是否是列表项 / Detect if it's a list item
            if re.match(r"^[\-\*+]\s", para) or re.match(r"^\d+\.\s", para):
                segment = Segment(
                    text=para,
                    type=SegmentType.LIST,
                    index=index,
                )
            # 检测是否是引用 / Detect if it's a quote
            elif para.startswith(">"):
                segment = Segment(
                    text=para.lstrip("> ").strip(),
                    type=SegmentType.QUOTE,
                    index=index,
                )
            else:
                segment = Segment(
                    text=para,
                    type=SegmentType.PARAGRAPH,
                    index=index,
                )

            segments.append(segment)
            index += 1

        return segments

    def parse_url(self, url: str) -> List[Segment]:
        """解析URL内容 / Parse URL content

        从URL获取内容并解析为段落列表。
        Fetch content from URL and parse into segment list.

        Args:
            url: 网页URL

        Returns:
            解析后的段落列表
            Parsed segment list

        Raises:
            urllib.error.URLError: URL访问失败
        """
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "NeuralCast/0.1.0"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                content = response.read().decode("utf-8", errors="replace")

            # 简单HTML提取：去除标签 / Simple HTML extraction: remove tags
            content = self._strip_html_tags(content)

            return self.parse_text(content)

        except urllib.error.URLError as e:
            raise urllib.error.URLError(f"无法访问URL {url}: {e}")

    def _parse_markdown(self, content: str) -> List[Segment]:
        """解析Markdown内容 / Parse Markdown content

        提取标题、段落、列表等结构化信息。
        Extract structured information like headings, paragraphs, lists.

        Args:
            content: Markdown文本

        Returns:
            解析后的段落列表
            Parsed segment list
        """
        if not content or not content.strip():
            return []

        content = clean_text(content)
        segments: List[Segment] = []
        index = 0

        lines = content.split("\n")
        i = 0

        while i < len(lines):
            line = lines[i]

            # 跳过空行 / Skip blank lines
            if not line.strip():
                i += 1
                continue

            # 解析标题 / Parse headings
            header_match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if header_match:
                level = len(header_match.group(1))
                title_text = header_match.group(2).strip()
                segments.append(
                    Segment(
                        text=title_text,
                        type=SegmentType.HEADER,
                        level=level,
                        index=index,
                    )
                )
                index += 1
                i += 1
                continue

            # 解析水平分隔线 / Parse horizontal rules
            if re.match(r"^[-*_]{3,}\s*$", line.strip()):
                segments.append(
                    Segment(
                        text="",
                        type=SegmentType.BREAK,
                        index=index,
                    )
                )
                index += 1
                i += 1
                continue

            # 解析代码块（跳过）/ Parse code blocks (skip)
            if line.strip().startswith("```"):
                code_end = i + 1
                while code_end < len(lines) and not lines[code_end].strip().startswith("```"):
                    code_end += 1
                i = code_end + 1
                continue

            # 解析列表 / Parse lists
            list_match = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.+)$", line)
            if list_match:
                list_items: List[str] = []
                while i < len(lines):
                    item_match = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.+)$", lines[i])
                    if item_match:
                        list_items.append(item_match.group(3).strip())
                        i += 1
                    elif lines[i].strip() and not lines[i].strip().startswith("#"):
                        # 继续的段落文本 / Continued paragraph text
                        list_items[-1] += " " + lines[i].strip()
                        i += 1
                    else:
                        break

                if list_items:
                    list_text = "；".join(list_items)
                    segments.append(
                        Segment(
                            text=list_text,
                            type=SegmentType.LIST,
                            index=index,
                        )
                    )
                    index += 1
                continue

            # 解析引用 / Parse blockquotes
            if line.strip().startswith(">"):
                quote_lines: List[str] = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    quote_lines.append(lines[i].strip().lstrip("> ").strip())
                    i += 1
                quote_text = " ".join(quote_lines)
                segments.append(
                    Segment(
                        text=quote_text,
                        type=SegmentType.QUOTE,
                        index=index,
                    )
                )
                index += 1
                continue

            # 解析段落（可能跨多行）/ Parse paragraphs (may span multiple lines)
            para_lines: List[str] = []
            while i < len(lines) and lines[i].strip():
                if (
                    lines[i].strip().startswith("#")
                    or lines[i].strip().startswith("```")
                    or re.match(r"^[-*_]{3,}\s*$", lines[i].strip())
                    or re.match(r"^(\s*)([-*+]|\d+\.)\s+", lines[i])
                ):
                    break
                para_lines.append(lines[i].strip())
                i += 1

            if para_lines:
                para_text = " ".join(para_lines)
                segments.append(
                    Segment(
                        text=para_text,
                        type=SegmentType.PARAGRAPH,
                        index=index,
                    )
                )
                index += 1

        return segments

    def _parse_html(self, content: str) -> List[Segment]:
        """解析HTML内容 / Parse HTML content

        简单的HTML解析，提取文本内容。
        Simple HTML parsing, extract text content.

        Args:
            content: HTML文本

        Returns:
            解析后的段落列表
            Parsed segment list
        """
        # 去除脚本和样式 / Remove scripts and styles
        content = re.sub(r"<script[^>]*>[\s\S]*?</script>", "", content, flags=re.IGNORECASE)
        content = re.sub(r"<style[^>]*>[\s\S]*?</style>", "", content, flags=re.IGNORECASE)

        # 提取文本 / Extract text
        content = self._strip_html_tags(content)

        return self.parse_text(content)

    @staticmethod
    def _strip_html_tags(html: str) -> str:
        """去除HTML标签 / Strip HTML tags

        Args:
            html: HTML文本

        Returns:
            纯文本内容
            Plain text content
        """
        # 替换块级标签为换行 / Replace block-level tags with newlines
        block_tags = [
            "p", "div", "h[1-6]", "br", "li", "tr",
            "blockquote", "pre", "section", "article",
        ]
        for tag in block_tags:
            html = re.sub(rf"<{tag}[^>]*>", "\n", html, flags=re.IGNORECASE)
            html = re.sub(rf"</{tag}>", "\n", html, flags=re.IGNORECASE)

        # 去除所有其他标签 / Remove all other tags
        html = re.sub(r"<[^>]+>", "", html)

        # 解码HTML实体 / Decode HTML entities
        html = html.replace("&amp;", "&")
        html = html.replace("&lt;", "<")
        html = html.replace("&gt;", ">")
        html = html.replace("&quot;", '"')
        html = html.replace("&#39;", "'")
        html = html.replace("&nbsp;", " ")

        return html

    def split_segments(
        self, segments: List[Segment], max_length: int = 0
    ) -> List[Segment]:
        """将过长的段落分割为更小的段落 / Split overly long segments into smaller ones

        Args:
            segments: 原始段落列表
            max_length: 最大字符数（0表示使用实例默认值）

        Returns:
            分割后的段落列表
            Split segment list
        """
        if max_length <= 0:
            max_length = self.max_segment_length

        result: List[Segment] = []
        for segment in segments:
            if len(segment.text) <= max_length:
                result.append(segment)
            else:
                # 在句子边界分割 / Split at sentence boundaries
                sub_texts = self._split_at_sentences(segment.text, max_length)
                for j, sub_text in enumerate(sub_texts):
                    new_segment = Segment(
                        text=sub_text,
                        type=segment.type,
                        level=segment.level,
                        index=segment.index + j,
                        metadata=segment.metadata.copy(),
                        speaker=segment.speaker,
                    )
                    result.append(new_segment)

        # 重新编号 / Re-index
        for i, seg in enumerate(result):
            seg.index = i

        return result

    @staticmethod
    def _split_at_sentences(text: str, max_length: int) -> List[str]:
        """在句子边界处分割文本 / Split text at sentence boundaries

        Args:
            text: 要分割的文本
            max_length: 每段最大字符数

        Returns:
            分割后的文本列表
            List of split texts
        """
        if len(text) <= max_length:
            return [text]

        # 句子结束标记 / Sentence-ending markers
        sentence_endings = re.compile(r"([。！？.!?]+)")

        parts = sentence_endings.split(text)
        segments: List[str] = []
        current = ""

        for i, part in enumerate(parts):
            if len(current) + len(part) <= max_length:
                current += part
            else:
                if current:
                    segments.append(current.strip())
                current = part

        if current.strip():
            segments.append(current.strip())

        return segments if segments else [text]
