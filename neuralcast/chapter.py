"""
章节标记管理模块 / Chapter Marker Management Module

管理播客的章节标记，支持从内容段落自动生成章节、
导出为多种格式。
Manages podcast chapter markers, supports auto-generation from content segments,
and export to multiple formats.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from neuralcast.parser import Segment, SegmentType


@dataclass
class Chapter:
    """章节标记 / Chapter marker

    表示播客中的一个章节标记点。
    Represents a chapter marker point in a podcast.

    Attributes:
        title: 章节标题
        start_time: 开始时间（毫秒）
        end_time: 结束时间（毫秒）
        index: 章节序号
        metadata: 额外元数据
    """

    title: str
    start_time: int  # 毫秒 / milliseconds
    end_time: int = 0  # 毫秒 / milliseconds
    index: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "title": self.title,
            "start_time": self.start_time,
            "start_time_formatted": self._format_time(self.start_time),
            "end_time": self.end_time,
            "end_time_formatted": self._format_time(self.end_time),
            "index": self.index,
            "metadata": self.metadata,
        }

    @staticmethod
    def _format_time(ms: int) -> str:
        """将毫秒格式化为时间字符串 / Format milliseconds to time string

        Args:
            ms: 毫秒数

        Returns:
            格式化的时间字符串 "HH:MM:SS"
        """
        total_seconds = ms // 1000
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"


class ChapterManager:
    """章节标记管理器 / Chapter marker manager

    管理播客的章节标记，支持自动生成和多种格式导出。
    Manages podcast chapter markers, supports auto-generation and multi-format export.

    Examples:
        >>> manager = ChapterManager()
        >>> manager.add_chapter("开场", 0)
        >>> manager.add_chapter("第一部分", 30000)
        >>> chapters_json = manager.export_chapters("json")
    """

    def __init__(self):
        """初始化章节管理器 / Initialize chapter manager"""
        self._chapters: List[Chapter] = []

    @property
    def chapters(self) -> List[Chapter]:
        """获取所有章节 / Get all chapters"""
        return self._chapters

    @property
    def count(self) -> int:
        """获取章节数量 / Get chapter count"""
        return len(self._chapters)

    def add_chapter(
        self,
        title: str,
        start_time: int,
        end_time: int = 0,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Chapter:
        """添加章节标记 / Add chapter marker

        Args:
            title: 章节标题
            start_time: 开始时间（毫秒）
            end_time: 结束时间（毫秒，0表示未设定）
            metadata: 额外元数据

        Returns:
            创建的Chapter对象
            Created Chapter object
        """
        chapter = Chapter(
            title=title,
            start_time=start_time,
            end_time=end_time,
            index=len(self._chapters),
            metadata=metadata or {},
        )
        self._chapters.append(chapter)
        return chapter

    def remove_chapter(self, index: int) -> bool:
        """移除指定章节 / Remove specified chapter

        Args:
            index: 章节索引

        Returns:
            是否成功移除
            Whether successfully removed
        """
        if 0 <= index < len(self._chapters):
            self._chapters.pop(index)
            # 重新编号 / Re-index
            for i, ch in enumerate(self._chapters):
                ch.index = i
            return True
        return False

    def clear(self) -> None:
        """清空所有章节 / Clear all chapters"""
        self._chapters.clear()

    def generate_chapters_from_segments(
        self,
        segments: List[Segment],
        segment_durations: Optional[List[int]] = None,
    ) -> List[Chapter]:
        """从内容段落自动生成章节 / Auto-generate chapters from content segments

        基于标题段落自动创建章节标记。
        Auto-create chapter markers based on heading segments.

        Args:
            segments: 内容段落列表
            segment_durations: 每个段落的时长列表（毫秒），可选

        Returns:
            生成的章节列表
            Generated chapter list
        """
        self._chapters.clear()

        current_time = 0  # 当前累计时间（毫秒）/ Current cumulative time (ms)

        for i, segment in enumerate(segments):
            # 只从标题生成章节 / Only generate chapters from headings
            if segment.type == SegmentType.HEADER and segment.text:
                # 二级及以下标题作为章节 / H2 and below as chapters
                if segment.level >= 2:
                    self.add_chapter(
                        title=segment.text,
                        start_time=current_time,
                    )

            # 累计时间 / Accumulate time
            if segment_durations and i < len(segment_durations):
                current_time += segment_durations[i]
            else:
                # 估算时长 / Estimate duration
                from neuralcast.utils import estimate_duration

                duration_ms = int(estimate_duration(segment.text) * 1000)
                current_time += duration_ms

        # 更新结束时间 / Update end times
        for i in range(len(self._chapters) - 1):
            self._chapters[i].end_time = self._chapters[i + 1].start_time

        if self._chapters:
            self._chapters[-1].end_time = current_time

        return self._chapters

    def export_chapters(self, format_type: str = "json") -> str:
        """导出章节标记 / Export chapter markers

        支持的格式: json, csv, m4b, audacity
        Supported formats: json, csv, m4b, audacity

        Args:
            format_type: 导出格式

        Returns:
            格式化的章节标记字符串
            Formatted chapter marker string

        Raises:
            ValueError: 不支持的格式
        """
        exporters = {
            "json": self._export_json,
            "csv": self._export_csv,
            "m4b": self._export_m4b,
            "audacity": self._export_audacity,
        }

        exporter = exporters.get(format_type.lower())
        if not exporter:
            raise ValueError(
                f"不支持的章节格式: {format_type}，"
                f"支持: {', '.join(exporters.keys())}"
            )

        if not self._chapters:
            return ""

        return exporter()

    def _export_json(self) -> str:
        """导出为JSON格式 / Export as JSON format"""
        data = {
            "version": "1.0",
            "chapters": [ch.to_dict() for ch in self._chapters],
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def _export_csv(self) -> str:
        """导出为CSV格式 / Export as CSV format"""
        lines = ["Chapter,Start Time,End Time"]
        for ch in self._chapters:
            start = Chapter._format_time(ch.start_time)
            end = Chapter._format_time(ch.end_time) if ch.end_time else ""
            lines.append(f'"{ch.title}",{start},{end}')
        return "\n".join(lines)

    def _export_m4b(self) -> str:
        """导出为M4B章节格式 / Export as M4B chapter format

        使用简单的文本格式，可以被音频工具读取。
        Uses simple text format, readable by audio tools.
        """
        lines = ["CHAPTERS"]
        for ch in self._chapters:
            start = Chapter._format_time(ch.start_time)
            lines.append(f"{start} {ch.title}")
        return "\n".join(lines)

    def _export_audacity(self) -> str:
        """导出为Audacity标签格式 / Export as Audacity label format

        Audacity标签格式: 开始时间(秒) 结束时间(秒) 标题
        Audacity label format: start_time(sec) end_time(sec) title
        """
        lines = []
        for ch in self._chapters:
            start_sec = ch.start_time / 1000.0
            end_sec = ch.end_time / 1000.0 if ch.end_time else ""
            lines.append(f"{start_sec}\t{end_sec}\t{ch.title}")
        return "\n".join(lines)

    def save_chapters(self, output_path: str, format_type: str = "json") -> None:
        """保存章节标记到文件 / Save chapter markers to file

        Args:
            output_path: 输出文件路径
            format_type: 导出格式
        """
        content = self.export_chapters(format_type)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

    def load_chapters(self, input_path: str, format_type: str = "json") -> None:
        """从文件加载章节标记 / Load chapter markers from file

        Args:
            input_path: 输入文件路径
            format_type: 文件格式
        """
        with open(input_path, "r", encoding="utf-8") as f:
            content = f.read()

        if format_type == "json":
            data = json.loads(content)
            self._chapters.clear()
            for ch_data in data.get("chapters", []):
                self.add_chapter(
                    title=ch_data["title"],
                    start_time=ch_data["start_time"],
                    end_time=ch_data.get("end_time", 0),
                    metadata=ch_data.get("metadata", {}),
                )
        else:
            raise ValueError(f"从文件加载仅支持JSON格式 / File loading only supports JSON format")

    def get_chapter_at_time(self, time_ms: int) -> Optional[Chapter]:
        """获取指定时间点的章节 / Get chapter at specified time

        Args:
            time_ms: 时间点（毫秒）

        Returns:
            对应的章节，无则返回None
            Corresponding chapter, None if not found
        """
        for chapter in reversed(self._chapters):
            if time_ms >= chapter.start_time:
                return chapter
        return None

    def __repr__(self) -> str:
        return f"ChapterManager(chapters={self.count})"

    def __len__(self) -> int:
        return self.count

    def __iter__(self):
        return iter(self._chapters)
