"""
工具函数模块 / Utility Functions Module

提供播客生成过程中使用的各种工具函数。
Provides various utility functions used during podcast generation.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Optional


def format_duration(seconds: float) -> str:
    """格式化时长为可读字符串 / Format duration to human-readable string

    将秒数转换为 "HH:MM:SS" 或 "MM:SS" 格式。
    Convert seconds to "HH:MM:SS" or "MM:SS" format.

    Args:
        seconds: 时长（秒）

    Returns:
        格式化的时长字符串
        Formatted duration string

    Examples:
        >>> format_duration(3661)
        '1:01:01'
        >>> format_duration(65)
        '1:05'
        >>> format_duration(0)
        '0:00'
    """
    if seconds < 0:
        seconds = 0

    total_seconds = int(seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def estimate_duration(text: str, speed: float = 1.0) -> float:
    """估算文本的语音时长 / Estimate speech duration of text

    基于字符数和语速估算语音时长。
    Estimate speech duration based on character count and speed.

    Args:
        text: 要估算的文本
        speed: 语速倍率（1.0为正常语速）

    Returns:
        估算的时长（秒）
        Estimated duration in seconds
    """
    if not text:
        return 0.0

    # 统计字符数 / Count characters
    char_count = len(text)

    # 检测是否主要是CJK字符 / Detect if mainly CJK characters
    cjk_count = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    cjk_ratio = cjk_count / char_count if char_count > 0 else 0

    # CJK语言每秒约4-5个字符，拉丁语言每秒约14-15个字符
    # CJK: ~4-5 chars/sec, Latin: ~14-15 chars/sec
    if cjk_ratio > 0.3:
        # 主要是CJK字符 / Mainly CJK characters
        base_chars_per_sec = 4.5
    else:
        # 主要是拉丁字符 / Mainly Latin characters
        # 按单词计算，平均每单词5个字符
        word_count = len(text.split())
        base_chars_per_sec = word_count * 5 / max(len(text), 1) * 14.0
        base_chars_per_sec = max(base_chars_per_sec, 10.0)

    # 应用语速调整 / Apply speed adjustment
    duration = char_count / (base_chars_per_sec * speed)

    return round(duration, 2)


def clean_text(text: str) -> str:
    """清理文本中的特殊字符和多余空白 / Clean special characters and extra whitespace

    去除可能影响TTS效果的特殊字符，保留基本标点。
    Remove characters that may affect TTS, keep basic punctuation.

    Args:
        text: 要清理的文本

    Returns:
        清理后的文本
        Cleaned text
    """
    if not text:
        return ""

    # 去除控制字符（保留换行和制表符）
    # Remove control characters (keep newlines and tabs)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # 替换多个连续空行为单个空行 / Replace multiple blank lines with single
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 去除行首行尾空白 / Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)

    # 去除Markdown链接语法，保留文本 / Remove Markdown link syntax, keep text
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # 去除Markdown图片语法 / Remove Markdown image syntax
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)

    # 去除Markdown加粗/斜体标记 / Remove Markdown bold/italic markers
    text = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", text)
    text = re.sub(r"_{1,2}([^_]+)_{1,2}", r"\1", text)

    # 去除代码块标记 / Remove code block markers
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)

    return text.strip()


def split_long_text(text: str, max_length: int = 5000) -> list[str]:
    """将长文本分割为适合TTS处理的短段落 / Split long text into TTS-friendly segments

    在句子边界处分割文本，确保每个段落不超过最大长度。
    Split text at sentence boundaries, ensuring each segment is within max length.

    Args:
        text: 要分割的文本
        max_length: 每段最大字符数

    Returns:
        分割后的文本段落列表
        List of text segments
    """
    if not text or len(text) <= max_length:
        return [text] if text else []

    # 尝试在句子边界分割 / Try to split at sentence boundaries
    # 支持中英文句末标点 / Support Chinese and English sentence-ending punctuation
    sentence_endings = re.compile(r"[。！？.!?]+")

    segments: list[str] = []
    current_segment = ""

    sentences = sentence_endings.split(text)
    endings = sentence_endings.findall(text)

    for i, sentence in enumerate(sentences):
        if not sentence.strip():
            continue

        # 添加句末标点 / Add sentence-ending punctuation
        ending = endings[i] if i < len(endings) else ""
        sentence_with_ending = sentence + ending

        # 如果当前段落加上新句子不超过限制，则合并
        # If current segment plus new sentence is within limit, merge
        if len(current_segment) + len(sentence_with_ending) <= max_length:
            current_segment += sentence_with_ending
        else:
            # 保存当前段落 / Save current segment
            if current_segment.strip():
                segments.append(current_segment.strip())

            # 如果单个句子超过限制，强制分割 / If single sentence exceeds limit, force split
            if len(sentence_with_ending) > max_length:
                sub_segments = _force_split(sentence_with_ending, max_length)
                segments.extend(sub_segments[:-1])
                current_segment = sub_segments[-1] if sub_segments else ""
            else:
                current_segment = sentence_with_ending

    # 添加最后一段 / Add the last segment
    if current_segment.strip():
        segments.append(current_segment.strip())

    return segments


def _force_split(text: str, max_length: int) -> list[str]:
    """强制在指定长度处分割文本 / Force split text at specified length

    Args:
        text: 要分割的文本
        max_length: 每段最大字符数

    Returns:
        分割后的文本列表
        List of split text segments
    """
    segments: list[str] = []
    for i in range(0, len(text), max_length):
        segment = text[i : i + max_length]
        if segment:
            segments.append(segment)
    return segments


def download_file(url: str, output_path: str) -> str:
    """下载文件到指定路径 / Download file to specified path

    使用urllib下载文件，支持进度显示。
    Download file using urllib with progress display.

    Args:
        url: 文件URL
        output_path: 输出文件路径

    Returns:
        下载文件的本地路径
        Local path of the downloaded file

    Raises:
        urllib.error.URLError: 下载失败
        ValueError: URL为空
    """
    if not url:
        raise ValueError("URL不能为空 / URL cannot be empty")

    # 确保输出目录存在 / Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    try:
        urllib.request.urlretrieve(url, output_path)
        return output_path
    except urllib.error.URLError as e:
        raise urllib.error.URLError(f"下载失败 / Download failed: {e}")


def download_to_temp(url: str) -> str:
    """下载文件到临时目录 / Download file to temporary directory

    Args:
        url: 文件URL

    Returns:
        临时文件路径
        Temporary file path
    """
    suffix = Path(url).suffix or ".tmp"
    fd, temp_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    return download_file(url, temp_path)


def detect_input_type(input_source: str) -> str:
    """检测输入源的类型 / Detect the type of input source

    Args:
        input_source: 输入源字符串

    Returns:
        输入类型: "file", "url", "text"
        Input type: "file", "url", or "text"
    """
    if not input_source:
        return "text"

    # 检测URL / Detect URL
    url_patterns = [
        r"^https?://",
        r"^ftp://",
    ]
    for pattern in url_patterns:
        if re.match(pattern, input_source, re.IGNORECASE):
            return "url"

    # 检测文件路径 / Detect file path
    if os.path.isfile(input_source):
        return "file"

    # 默认为文本 / Default to text
    return "text"


def get_file_extension(file_path: str) -> str:
    """获取文件扩展名（小写）/ Get file extension in lowercase

    Args:
        file_path: 文件路径

    Returns:
        文件扩展名（不含点号）
        File extension without dot
    """
    return Path(file_path).suffix.lstrip(".").lower()


def ensure_output_dir(output_path: str) -> None:
    """确保输出文件的目录存在 / Ensure output file directory exists

    Args:
        output_path: 输出文件路径
    """
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)


def is_chinese_text(text: str) -> bool:
    """检测文本是否主要包含中文 / Detect if text is mainly Chinese

    Args:
        text: 要检测的文本

    Returns:
        如果中文字符占比超过30%则返回True
        True if Chinese characters ratio exceeds 30%
    """
    if not text:
        return False

    cjk_count = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    return cjk_count / len(text) > 0.3


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本到指定长度 / Truncate text to specified length

    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的文本
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


class ProgressCallback:
    """进度回调类 / Progress callback class

    用于跟踪和显示播客生成进度。
    Used to track and display podcast generation progress.
    """

    def __init__(self, total: int = 0, description: str = ""):
        """初始化进度回调 / Initialize progress callback

        Args:
            total: 总步骤数
            description: 进度描述
        """
        self.total = total
        self.current = 0
        self.description = description
        self._use_rich = False

        # 尝试使用rich进行美化输出 / Try to use rich for pretty output
        try:
            from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn

            self._progress = Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            )
            self._task_id = self._progress.add_task(
                description, total=total or 100
            )
            self._use_rich = True
        except ImportError:
            self._progress = None
            self._task_id = None

    def start(self) -> None:
        """开始进度显示 / Start progress display"""
        if self._use_rich and self._progress:
            self._progress.start()

    def update(self, n: int = 1, description: str = "") -> None:
        """更新进度 / Update progress

        Args:
            n: 增加的步数
            description: 新的描述文本
        """
        self.current += n
        if description:
            self.description = description

        if self._use_rich and self._progress and self._task_id is not None:
            self._progress.update(
                self._task_id,
                advance=n,
                description=self.description,
            )
        else:
            # 简单文本进度 / Simple text progress
            if self.total > 0:
                percent = min(self.current / self.total * 100, 100)
                sys.stderr.write(
                    f"\r{self.description}: {percent:.0f}% ({self.current}/{self.total})"
                )
                sys.stderr.flush()

    def finish(self) -> None:
        """完成进度显示 / Finish progress display"""
        if self._use_rich and self._progress:
            self._progress.stop()
        else:
            sys.stderr.write("\n")
            sys.stderr.flush()


def create_progress_bar(total: int = 0, description: str = "") -> ProgressCallback:
    """创建进度条 / Create a progress bar

    根据环境自动选择rich或简单文本进度条。
    Automatically choose rich or simple text progress bar based on environment.

    Args:
        total: 总步骤数
        description: 进度描述

    Returns:
        ProgressCallback实例
    """
    return ProgressCallback(total=total, description=description)
