"""
音频混合器模块 / Audio Mixer Module

负责音频段合并、背景音乐添加、语速/音调调整等音频处理功能。
Handles audio segment merging, background music addition,
speed/pitch adjustment, and other audio processing.
"""

from __future__ import annotations

import os
import tempfile
from typing import List, Optional, Tuple


class AudioMixer:
    """音频混合器 / Audio mixer

    使用pydub处理音频（可选依赖），无pydub时提供基础文件合并功能。
    Uses pydub for audio processing (optional dependency), provides basic
    file merging when pydub is not available.

    Examples:
        >>> mixer = AudioMixer()
        >>> mixer.mix_voice_segments(["seg1.mp3", "seg2.mp3"], "output.mp3")
    """

    def __init__(self, use_pydub: bool = True):
        """初始化音频混合器 / Initialize audio mixer

        Args:
            use_pydub: 是否尝试使用pydub（默认True）
        """
        self._use_pydub = False
        self._pydub_available = False

        if use_pydub:
            self._check_pydub()

    def _check_pydub(self) -> None:
        """检查pydub是否可用 / Check if pydub is available"""
        try:
            from pydub import AudioSegment  # noqa: F401

            self._pydub_available = True
            self._use_pydub = True
        except ImportError:
            self._pydub_available = False
            self._use_pydub = False

    @property
    def pydub_available(self) -> bool:
        """pydub是否可用 / Whether pydub is available"""
        return self._pydub_available

    def mix_voice_segments(
        self,
        segment_files: List[str],
        output_path: str,
        silence_ms: int = 800,
    ) -> str:
        """合并多个语音段为一个音频文件 / Merge multiple voice segments into one audio file

        Args:
            segment_files: 语音段文件路径列表
            output_path: 输出文件路径
            silence_ms: 段落间静音时长（毫秒）

        Returns:
            输出文件路径
            Output file path

        Raises:
            FileNotFoundError: 输入文件不存在
            RuntimeError: 音频处理失败
        """
        # 验证输入文件 / Validate input files
        valid_files = []
        for f in segment_files:
            if f and os.path.isfile(f):
                valid_files.append(f)
            elif f:
                # 跳过不存在的文件，但记录警告 / Skip missing files but log warning
                import sys

                sys.stderr.write(f"警告: 文件不存在，跳过: {f}\n")

        if not valid_files:
            raise RuntimeError("没有有效的音频文件可以合并 / No valid audio files to merge")

        if self._use_pydub and self._pydub_available:
            return self._mix_with_pydub(valid_files, output_path, silence_ms)
        else:
            return self._mix_basic(valid_files, output_path, silence_ms)

    def _mix_with_pydub(
        self,
        segment_files: List[str],
        output_path: str,
        silence_ms: int,
    ) -> str:
        """使用pydub合并音频 / Merge audio using pydub

        Args:
            segment_files: 音频文件列表
            output_path: 输出路径
            silence_ms: 静音时长

        Returns:
            输出文件路径
        """
        from pydub import AudioSegment

        combined = AudioSegment.empty()

        # 添加开头的静音 / Add leading silence
        combined += AudioSegment.silent(duration=500)

        for i, file_path in enumerate(segment_files):
            try:
                segment = AudioSegment.from_file(file_path)

                # 添加段落间静音 / Add inter-segment silence
                if i > 0:
                    combined += AudioSegment.silent(duration=silence_ms)

                combined += segment

            except Exception as e:
                import sys

                sys.stderr.write(f"警告: 无法读取音频文件 {file_path}: {e}\n")
                continue

        # 添加结尾静音 / Add trailing silence
        combined += AudioSegment.silent(duration=1000)

        # 确保输出目录存在 / Ensure output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # 导出 / Export
        combined.export(output_path, format=self._get_format(output_path))
        return output_path

    def _mix_basic(
        self,
        segment_files: List[str],
        output_path: str,
        silence_ms: int,
    ) -> str:
        """基础音频合并（无pydub时使用）/ Basic audio merging (without pydub)

        使用二进制拼接方式合并MP3文件（简单但可能有瑕疵）。
        Uses binary concatenation to merge MP3 files (simple but may have artifacts).

        Args:
            segment_files: 音频文件列表
            output_path: 输出路径
            silence_ms: 静音时长（基础模式下忽略）

        Returns:
            输出文件路径
        """
        # 确保输出目录存在 / Ensure output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        with open(output_path, "wb") as outfile:
            for file_path in segment_files:
                try:
                    with open(file_path, "rb") as infile:
                        outfile.write(infile.read())
                except Exception as e:
                    import sys

                    sys.stderr.write(f"警告: 无法读取文件 {file_path}: {e}\n")

        return output_path

    def add_background_music(
        self,
        voice_path: str,
        bgm_path: str,
        output_path: str,
        volume: float = 0.15,
        loop: bool = True,
    ) -> str:
        """添加背景音乐 / Add background music

        Args:
            voice_path: 语音文件路径
            bgm_path: 背景音乐文件路径
            output_path: 输出文件路径
            volume: 背景音乐音量（0.0-1.0）
            loop: 是否循环背景音乐

        Returns:
            输出文件路径

        Raises:
            FileNotFoundError: 输入文件不存在
            RuntimeError: pydub不可用
        """
        if not os.path.isfile(voice_path):
            raise FileNotFoundError(f"语音文件不存在: {voice_path}")
        if not os.path.isfile(bgm_path):
            raise FileNotFoundError(f"背景音乐文件不存在: {bgm_path}")

        if not self._pydub_available:
            import sys

            sys.stderr.write(
                "警告: pydub未安装，无法添加背景音乐。"
                "请安装pydub: pip install pydub\n"
            )
            # 直接复制语音文件 / Simply copy voice file
            import shutil

            shutil.copy2(voice_path, output_path)
            return output_path

        from pydub import AudioSegment

        # 加载音频 / Load audio
        voice = AudioSegment.from_file(voice_path)
        bgm = AudioSegment.from_file(bgm_path)

        # 调整背景音乐音量 / Adjust BGM volume
        bgm = bgm - (20 * (1 - volume))  # 转换为dB

        # 循环背景音乐以匹配语音长度 / Loop BGM to match voice length
        if loop and len(bgm) < len(voice):
            # 计算需要循环的次数 / Calculate loop count
            repeat_count = (len(voice) // len(bgm)) + 1
            bgm = bgm * repeat_count

        # 裁剪背景音乐到语音长度 / Trim BGM to voice length
        bgm = bgm[: len(voice)]

        # 淡入淡出背景音乐 / Fade in/out BGM
        bgm = bgm.fade_in(3000).fade_out(3000)

        # 混合 / Overlay
        mixed = voice.overlay(bgm)

        # 确保输出目录存在 / Ensure output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # 导出 / Export
        mixed.export(output_path, format=self._get_format(output_path))
        return output_path

    def adjust_speed(self, input_path: str, output_path: str, speed: float) -> str:
        """调整音频播放速度 / Adjust audio playback speed

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            speed: 速度倍率（0.5-2.0）

        Returns:
            输出文件路径
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"音频文件不存在: {input_path}")

        if not self._pydub_available:
            import sys

            sys.stderr.write("警告: pydub未安装，无法调整语速。\n")
            import shutil

            shutil.copy2(input_path, output_path)
            return output_path

        from pydub import AudioSegment

        audio = AudioSegment.from_file(input_path)

        # 通过修改帧率来调整速度 / Adjust speed by modifying frame rate
        if speed != 1.0:
            new_frame_rate = int(audio.frame_rate * speed)
            audio = audio._spawn(audio.raw_data, overrides={"frame_rate": new_frame_rate})
            audio = audio.set_frame_rate(audio.frame_rate)

        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        audio.export(output_path, format=self._get_format(output_path))
        return output_path

    def adjust_pitch(self, input_path: str, output_path: str, pitch_semitones: int) -> str:
        """调整音频音调 / Adjust audio pitch

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            pitch_semitones: 音调偏移（半音，-12到12）

        Returns:
            输出文件路径
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"音频文件不存在: {input_path}")

        if not self._pydub_available:
            import sys

            sys.stderr.write("警告: pydub未安装，无法调整音调。\n")
            import shutil

            shutil.copy2(input_path, output_path)
            return output_path

        from pydub import AudioSegment

        audio = AudioSegment.from_file(input_path)

        # 通过修改帧率实现简单音调变化
        # Simple pitch change by modifying frame rate
        if pitch_semitones != 0:
            # 每个半音的频率比率 / Frequency ratio per semitone
            ratio = 2 ** (pitch_semitones / 12.0)
            new_frame_rate = int(audio.frame_rate / ratio)
            audio = audio._spawn(audio.raw_data, overrides={"frame_rate": new_frame_rate})
            audio = audio.set_frame_rate(int(audio.frame_rate * ratio))

        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        audio.export(output_path, format=self._get_format(output_path))
        return output_path

    def add_silence(
        self,
        input_path: str,
        output_path: str,
        duration_ms: int = 1000,
        position: str = "end",
    ) -> str:
        """添加静音 / Add silence

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            duration_ms: 静音时长（毫秒）
            position: 位置（"start", "end", "both"）

        Returns:
            输出文件路径
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"音频文件不存在: {input_path}")

        if not self._pydub_available:
            import shutil

            shutil.copy2(input_path, output_path)
            return output_path

        from pydub import AudioSegment

        audio = AudioSegment.from_file(input_path)
        silence = AudioSegment.silent(duration=duration_ms)

        if position == "start":
            audio = silence + audio
        elif position == "end":
            audio = audio + silence
        elif position == "both":
            audio = silence + audio + silence

        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        audio.export(output_path, format=self._get_format(output_path))
        return output_path

    def get_audio_duration(self, file_path: str) -> float:
        """获取音频时长 / Get audio duration

        Args:
            file_path: 音频文件路径

        Returns:
            时长（秒）
            Duration in seconds
        """
        if not os.path.isfile(file_path):
            return 0.0

        if self._pydub_available:
            try:
                from pydub import AudioSegment

                audio = AudioSegment.from_file(file_path)
                return audio.duration_seconds
            except Exception:
                return 0.0
        else:
            # 粗略估算 / Rough estimation
            file_size = os.path.getsize(file_path)
            # MP3约128kbps / MP3 ~128kbps
            estimated_bitrate = 128000 / 8  # bytes per second
            return file_size / estimated_bitrate if estimated_bitrate > 0 else 0.0

    def export(
        self,
        audio,
        output_path: str,
        format_type: Optional[str] = None,
    ) -> str:
        """导出音频文件 / Export audio file

        Args:
            audio: pydub AudioSegment对象
            output_path: 输出路径
            format_type: 格式（None则从文件扩展名推断）

        Returns:
            输出文件路径
        """
        if not self._pydub_available:
            raise RuntimeError("pydub未安装，无法导出音频 / pydub not installed")

        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        fmt = format_type or self._get_format(output_path)
        audio.export(output_path, format=fmt)
        return output_path

    @staticmethod
    def _get_format(file_path: str) -> str:
        """从文件路径获取音频格式 / Get audio format from file path

        Args:
            file_path: 文件路径

        Returns:
            格式字符串
            Format string
        """
        ext = os.path.splitext(file_path)[1].lstrip(".").lower()
        format_map = {
            "mp3": "mp3",
            "wav": "wav",
            "ogg": "ogg",
            "flac": "flac",
            "aac": "adts",
            "m4a": "ipod",
        }
        return format_map.get(ext, "mp3")
