"""
NeuralCast - 轻量级本地AI播客自动化生成引擎
NeuralCast - Lightweight Local AI Podcast Automation Engine

将Markdown/文本/URL内容自动转换为带有多说话人、背景音乐、章节标记的专业播客音频。
Automatically convert Markdown/text/URL content into professional podcast audio
with multiple speakers, background music, and chapter markers.
"""

__version__ = "0.1.0"
__author__ = "NeuralCast Team"
__description__ = "Lightweight Local AI Podcast Automation Engine"
__license__ = "MIT"

# 核心模块导出 / Core module exports
from neuralcast.engine import PodcastEngine
from neuralcast.config import PodcastConfig
from neuralcast.parser import ContentParser
from neuralcast.speaker import SpeakerManager
from neuralcast.audio_mixer import AudioMixer
from neuralcast.chapter import ChapterManager
from neuralcast.templates import TemplateManager

__all__ = [
    "PodcastEngine",
    "PodcastConfig",
    "ContentParser",
    "SpeakerManager",
    "AudioMixer",
    "ChapterManager",
    "TemplateManager",
]
