"""
核心播客生成引擎 / Core Podcast Generation Engine

NeuralCast的核心模块，负责协调整个播客生成流程：
内容解析、说话人分配、语音合成、音频混合和章节标记。
Core module of NeuralCast, responsible for coordinating the entire
podcast generation workflow: content parsing, speaker assignment,
voice synthesis, audio mixing, and chapter marking.
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from typing import Any, Callable, Dict, List, Optional, Tuple

from neuralcast.audio_mixer import AudioMixer
from neuralcast.chapter import ChapterManager
from neuralcast.config import PodcastConfig
from neuralcast.parser import ContentParser, Segment, SegmentType
from neuralcast.speaker import SpeakerManager
from neuralcast.templates import TemplateManager
from neuralcast.utils import (
    ProgressCallback,
    clean_text,
    create_progress_bar,
    ensure_output_dir,
    estimate_duration,
    split_long_text,
)


class PodcastEngine:
    """播客生成引擎 / Podcast generation engine

    协调整个播客生成流程的核心引擎。
    Core engine that coordinates the entire podcast generation workflow.

    Examples:
        >>> engine = PodcastEngine()
        >>> config = PodcastConfig(input_source="article.md", output_path="podcast.mp3")
        >>> result = await engine.generate(config)
        >>> print(result["output_path"])
    """

    def __init__(self, config: Optional[PodcastConfig] = None):
        """初始化播客引擎 / Initialize podcast engine

        Args:
            config: 播客配置（可选，后续可通过generate传入）
        """
        self.config = config

        # 初始化子模块 / Initialize sub-modules
        self.parser = ContentParser()
        self.speaker_manager = SpeakerManager()
        self.template_manager = TemplateManager()
        self.audio_mixer = AudioMixer()
        self.chapter_manager = ChapterManager()

        # 临时文件管理 / Temporary file management
        self._temp_files: List[str] = []

        # 进度回调 / Progress callback
        self._progress_callback: Optional[Callable[[str, int, int], None]] = None

    def set_progress_callback(
        self, callback: Optional[Callable[[str, int, int], None]]
    ) -> None:
        """设置进度回调 / Set progress callback

        Args:
            callback: 回调函数，参数为(stage, current, total)
        """
        self._progress_callback = callback

    def _report_progress(self, stage: str, current: int, total: int) -> None:
        """报告进度 / Report progress

        Args:
            stage: 当前阶段
            current: 当前进度
            total: 总量
        """
        if self._progress_callback:
            self._progress_callback(stage, current, total)

    async def generate(
        self,
        config: Optional[PodcastConfig] = None,
    ) -> Dict[str, Any]:
        """生成播客 / Generate podcast

        完整的播客生成流程：
        1. 解析输入内容
        2. 分配说话人
        3. 合成语音
        4. 混合音频
        5. 添加章节标记

        Complete podcast generation workflow:
        1. Parse input content
        2. Assign speakers
        3. Synthesize voice
        4. Mix audio
        5. Add chapter markers

        Args:
            config: 播客配置

        Returns:
            生成结果字典，包含output_path、duration等信息
            Generation result dict with output_path, duration, etc.
        """
        if config:
            self.config = config
        if not self.config:
            raise ValueError("请提供播客配置 / Please provide podcast config")

        # 验证配置 / Validate config
        errors = self.config.validate()
        if errors:
            raise ValueError(f"配置错误: {'; '.join(errors)}")

        # 应用自定义声音映射 / Apply custom voice mapping
        if self.config.voice_mapping:
            self.speaker_manager.set_voice_mapping(self.config.voice_mapping)

        # 设置语言 / Set language
        self.speaker_manager.language = self.config.language

        try:
            # 步骤1: 解析内容 / Step 1: Parse content
            self._report_progress("解析内容", 0, 5)
            segments = self._parse_content(self.config.input_source)

            if not segments:
                raise ValueError("未能解析到有效内容 / No valid content parsed")

            # 步骤2: 分配说话人 / Step 2: Assign speakers
            self._report_progress("分配说话人", 1, 5)
            segments = self._assign_speakers(segments, self.config.template_name)

            # 步骤3: 合成语音 / Step 3: Synthesize voice
            self._report_progress("合成语音", 2, 5)
            voice_files = await self._synthesize_segments(segments)

            # 步骤4: 混合音频 / Step 4: Mix audio
            self._report_progress("混合音频", 3, 5)
            output_path = self._mix_audio(voice_files)

            # 步骤5: 添加背景音乐（可选）/ Step 5: Add BGM (optional)
            if self.config.bgm_path:
                self._report_progress("添加背景音乐", 4, 5)
                output_path = self._add_bgm(output_path)

            # 步骤6: 生成章节（可选）/ Step 6: Generate chapters (optional)
            if self.config.enable_chapters:
                self.chapter_manager.generate_chapters_from_segments(segments)
                chapter_file = self._export_chapters(output_path)
            else:
                chapter_file = None

            self._report_progress("完成", 5, 5)

            # 获取音频时长 / Get audio duration
            duration = self.audio_mixer.get_audio_duration(output_path)

            return {
                "output_path": output_path,
                "chapter_file": chapter_file,
                "duration": duration,
                "segments_count": len(segments),
                "format": self.config.output_format,
                "template": self.config.template_name,
                "backend": self.config.backend,
            }

        finally:
            # 清理临时文件 / Clean up temporary files
            self._cleanup_temp_files()

    def _parse_content(self, input_source: str) -> List[Segment]:
        """解析输入内容 / Parse input content

        Args:
            input_source: 输入源

        Returns:
            解析后的段落列表
            Parsed segment list
        """
        segments = self.parser.parse(input_source)

        # 分割过长的段落 / Split overly long segments
        segments = self.parser.split_segments(
            segments, self.config.max_segment_length if self.config else 5000
        )

        return segments

    def _assign_speakers(
        self, segments: List[Segment], template_name: str
    ) -> List[Segment]:
        """根据模板分配说话人 / Assign speakers based on template

        Args:
            segments: 段落列表
            template_name: 模板名称

        Returns:
            分配了说话人的段落列表
            Segments with assigned speakers
        """
        alternate_counter = 0  # 交替计数器 / Alternation counter

        for segment in segments:
            # 根据模板规则分配 / Assign based on template rules
            rule = self.template_manager.assign_speaker(
                template_name=template_name,
                segment_type=segment.type.value,
                segment_index=alternate_counter,
            )

            if rule == "alternate":
                # 交替分配 / Alternate assignment
                roles = self.template_manager.get_template(template_name).roles
                if roles:
                    segment.speaker = roles[alternate_counter % len(roles)]
            else:
                segment.speaker = rule

            alternate_counter += 1

        return segments

    async def _synthesize_segments(self, segments: List[Segment]) -> List[str]:
        """合成所有语音段 / Synthesize all voice segments

        Args:
            segments: 段落列表

        Returns:
            生成的音频文件路径列表
            List of generated audio file paths
        """
        voice_files: List[str] = []
        total = len(segments)

        for i, segment in enumerate(segments):
            if not segment.text.strip():
                continue

            self._report_progress(
                f"合成语音 ({i + 1}/{total})",
                i,
                total,
            )

            try:
                # 获取声音 / Get voice
                voice_id = self.speaker_manager.get_voice(
                    self.config.language if self.config else "zh",
                    segment.speaker or "host",
                )

                # 合成语音 / Synthesize voice
                audio_path = await self._synthesize_segment(
                    text=segment.text,
                    voice=voice_id,
                    speed=self.config.speed if self.config else 1.0,
                    pitch=self.config.pitch if self.config else 0,
                    backend=self.config.backend if self.config else "edge",
                )

                if audio_path:
                    voice_files.append(audio_path)

            except Exception as e:
                import sys

                sys.stderr.write(
                    f"警告: 合成段落 {i} 失败: {e}\n"
                )
                continue

        return voice_files

    async def _synthesize_segment(
        self,
        text: str,
        voice: str,
        speed: float = 1.0,
        pitch: int = 0,
        backend: str = "edge",
    ) -> Optional[str]:
        """合成单个语音段 / Synthesize a single voice segment

        Args:
            text: 要合成的文本
            voice: 声音ID
            speed: 语速
            pitch: 音调
            backend: TTS后端

        Returns:
            生成的音频文件路径，失败返回None
            Generated audio file path, None on failure
        """
        # 清理文本 / Clean text
        text = clean_text(text)
        if not text:
            return None

        # 分割过长的文本 / Split overly long text
        text_parts = split_long_text(text, max_length=5000)

        if len(text_parts) == 1:
            # 单段文本直接合成 / Single segment, synthesize directly
            return await self._tts_speak(text_parts[0], voice, speed, pitch, backend)
        else:
            # 多段文本分别合成后合并 / Multiple segments, synthesize separately then merge
            part_files: List[str] = []
            for part in text_parts:
                file_path = await self._tts_speak(part, voice, speed, pitch, backend)
                if file_path:
                    part_files.append(file_path)

            if not part_files:
                return None

            if len(part_files) == 1:
                return part_files[0]

            # 合并多个部分 / Merge multiple parts
            fd, merged_path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            self._temp_files.append(merged_path)

            self.audio_mixer.mix_voice_segments(part_files, merged_path, silence_ms=300)
            return merged_path

    async def _tts_speak(
        self,
        text: str,
        voice: str,
        speed: float,
        pitch: int,
        backend: str,
    ) -> Optional[str]:
        """TTS语音合成 / TTS voice synthesis

        Args:
            text: 文本
            voice: 声音ID
            speed: 语速
            pitch: 音调
            backend: TTS后端

        Returns:
            音频文件路径
        """
        if backend == "edge":
            return await self._edge_tts_speak(text, voice, speed, pitch)
        elif backend == "pyttsx3":
            return self._pyttsx3_speak(text, voice, speed)
        else:
            raise ValueError(f"不支持的TTS后端: {backend}")

    async def _edge_tts_speak(
        self,
        text: str,
        voice: str,
        speed: float,
        pitch: int,
    ) -> Optional[str]:
        """使用Edge TTS合成语音 / Synthesize voice using Edge TTS

        Args:
            text: 文本
            voice: 声音ID
            speed: 语速
            pitch: 音调

        Returns:
            音频文件路径
        """
        try:
            import edge_tts

            # 创建临时文件 / Create temp file
            fd, output_path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            self._temp_files.append(output_path)

            # 构建通信 / Build communicate
            rate_str = f"+{int((speed - 1) * 100)}%" if speed >= 1 else f"{int((speed - 1) * 100)}%"
            pitch_str = f"+{pitch}Hz" if pitch >= 0 else f"{pitch}Hz"

            communicate = edge_tts.Communicate(
                text=text,
                voice=voice,
                rate=rate_str,
                pitch=pitch_str,
            )

            await communicate.save(output_path)

            # 验证文件是否有效 / Verify file is valid
            if os.path.isfile(output_path) and os.path.getsize(output_path) > 0:
                return output_path
            else:
                return None

        except ImportError:
            import sys

            sys.stderr.write(
                "错误: edge-tts未安装。请运行: pip install edge-tts\n"
            )
            return None
        except Exception as e:
            import sys

            sys.stderr.write(f"Edge TTS合成失败: {e}\n")
            return None

    def _pyttsx3_speak(
        self,
        text: str,
        voice: str,
        speed: float,
    ) -> Optional[str]:
        """使用pyttsx3合成语音 / Synthesize voice using pyttsx3

        Args:
            text: 文本
            voice: 声音ID（pyttsx3中可能不完全匹配）
            speed: 语速

        Returns:
            音频文件路径
        """
        try:
            import pyttsx3

            engine = pyttsx3.init()

            # 设置语速 / Set speed
            rate = engine.getProperty("rate")
            engine.setProperty("rate", int(rate * speed))

            # 尝试设置声音 / Try to set voice
            voices = engine.getProperty("voices")
            target_voice = None

            for v in voices:
                if voice in v.id or voice in v.name:
                    target_voice = v.id
                    break

            if target_voice:
                engine.setProperty("voice", target_voice)

            # 创建临时文件 / Create temp file
            fd, output_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            self._temp_files.append(output_path)

            engine.save_to_file(text, output_path)
            engine.runAndWait()

            if os.path.isfile(output_path) and os.path.getsize(output_path) > 0:
                return output_path
            else:
                return None

        except ImportError:
            import sys

            sys.stderr.write(
                "错误: pyttsx3未安装。请运行: pip install pyttsx3\n"
            )
            return None
        except Exception as e:
            import sys

            sys.stderr.write(f"pyttsx3合成失败: {e}\n")
            return None

    def _mix_audio(self, voice_files: List[str]) -> str:
        """混合音频文件 / Mix audio files

        Args:
            voice_files: 语音文件列表

        Returns:
            输出文件路径
        """
        if not self.config:
            raise ValueError("配置未设置 / Config not set")

        output_path = self.config.output_path
        ensure_output_dir(output_path)

        # 确保输出格式正确 / Ensure correct output format
        base, _ = os.path.splitext(output_path)
        output_path = f"{base}.{self.config.output_format}"

        silence_duration = self.config.silence_duration
        self.audio_mixer.mix_voice_segments(voice_files, output_path, silence_ms=silence_duration)

        return output_path

    def _add_bgm(self, voice_path: str) -> str:
        """添加背景音乐 / Add background music

        Args:
            voice_path: 语音文件路径

        Returns:
            输出文件路径
        """
        if not self.config or not self.config.bgm_path:
            return voice_path

        # 创建带BGM的输出路径 / Create output path with BGM
        base, ext = os.path.splitext(voice_path)
        bgm_output_path = f"{base}_with_bgm{ext}"

        self.audio_mixer.add_background_music(
            voice_path=voice_path,
            bgm_path=self.config.bgm_path,
            output_path=bgm_output_path,
            volume=self.config.bgm_volume,
        )

        return bgm_output_path

    def _export_chapters(self, audio_path: str) -> Optional[str]:
        """导出章节标记 / Export chapter markers

        Args:
            audio_path: 音频文件路径

        Returns:
            章节文件路径
        """
        if not self.chapter_manager.chapters:
            return None

        base, _ = os.path.splitext(audio_path)
        chapter_path = f"{base}_chapters.json"

        self.chapter_manager.save_chapters(chapter_path, format_type="json")
        return chapter_path

    def _cleanup_temp_files(self) -> None:
        """清理临时文件 / Clean up temporary files"""
        for file_path in self._temp_files:
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
            except OSError:
                pass
        self._temp_files.clear()

    def __del__(self):
        """析构函数，清理临时文件 / Destructor, clean up temporary files"""
        self._cleanup_temp_files()
