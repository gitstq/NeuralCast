"""
CLI入口模块 / CLI Entry Module

NeuralCast命令行界面，使用argparse实现。
NeuralCast command-line interface, implemented with argparse.

支持的命令 / Supported commands:
    neuralcast generate    - 从文件/文本/URL生成播客
    neuralcast list-voices - 列出所有可用声音
    neuralcast templates   - 列出内置模板
    neuralcast version     - 显示版本信息
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from typing import List, Optional


def create_parser() -> argparse.ArgumentParser:
    """创建CLI参数解析器 / Create CLI argument parser

    Returns:
        配置好的ArgumentParser实例
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(
        prog="neuralcast",
        description="NeuralCast - 轻量级本地AI播客自动化生成引擎\n"
        "Lightweight Local AI Podcast Automation Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例 / Examples:\n"
            "  neuralcast generate -i article.md -o podcast.mp3\n"
            "  neuralcast generate -i article.md -t interview -b bgm.mp3\n"
            "  neuralcast generate -i article.md -v host:zh-CN-YunxiNeural,guest:zh-CN-XiaoyiNeural\n"
            "  neuralcast list-voices -l zh\n"
            "  neuralcast templates\n"
            "  neuralcast version\n"
        ),
    )

    # 添加子命令 / Add subcommands
    subparsers = parser.add_subparsers(dest="command", help="可用命令 / Available commands")

    # generate命令 / generate command
    generate_parser = subparsers.add_parser(
        "generate",
        help="从文件/文本/URL生成播客 / Generate podcast from file/text/URL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    generate_parser.add_argument(
        "-i", "--input",
        type=str,
        default="",
        help="输入源（文件路径、文本内容或URL）/ Input source (file path, text, or URL)",
    )
    generate_parser.add_argument(
        "-o", "--output",
        type=str,
        default="output.mp3",
        help="输出文件路径（默认: output.mp3）/ Output file path (default: output.mp3)",
    )
    generate_parser.add_argument(
        "-v", "--voices",
        type=str,
        default="",
        help='说话人声音映射，如 "host:zh-CN-YunxiNeural,guest:zh-CN-XiaoyiNeural"\n'
        "Speaker voice mapping, e.g. 'host:zh-CN-YunxiNeural,guest:zh-CN-XiaoyiNeural'",
    )
    generate_parser.add_argument(
        "-t", "--template",
        type=str,
        default="interview",
        choices=["interview", "story", "news", "tech", "solo"],
        help="播客模板（默认: interview）/ Podcast template (default: interview)",
    )
    generate_parser.add_argument(
        "-b", "--bgm",
        type=str,
        default=None,
        help="背景音乐文件路径 / Background music file path",
    )
    generate_parser.add_argument(
        "--bgm-volume",
        type=float,
        default=0.15,
        help="背景音乐音量 0.0-1.0（默认: 0.15）/ BGM volume 0.0-1.0 (default: 0.15)",
    )
    generate_parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="语速 0.5-2.0（默认: 1.0）/ Speech speed 0.5-2.0 (default: 1.0)",
    )
    generate_parser.add_argument(
        "--pitch",
        type=int,
        default=0,
        help="音调 -20到20（默认: 0）/ Pitch -20 to 20 (default: 0)",
    )
    generate_parser.add_argument(
        "--format",
        type=str,
        default="mp3",
        choices=["mp3", "wav", "ogg"],
        help="输出格式（默认: mp3）/ Output format (default: mp3)",
    )
    generate_parser.add_argument(
        "--chapters",
        action="store_true",
        default=False,
        help="启用章节标记 / Enable chapter markers",
    )
    generate_parser.add_argument(
        "--backend",
        type=str,
        default="edge",
        choices=["edge", "pyttsx3"],
        help="TTS后端（默认: edge）/ TTS backend (default: edge)",
    )
    generate_parser.add_argument(
        "-l", "--language",
        type=str,
        default="zh",
        choices=["zh", "en", "ja", "ko"],
        help="语言（默认: zh）/ Language (default: zh)",
    )
    generate_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出 / Disable colored output",
    )

    # list-voices命令 / list-voices command
    voices_parser = subparsers.add_parser(
        "list-voices",
        help="列出所有可用声音 / List all available voices",
    )
    voices_parser.add_argument(
        "-l", "--language",
        type=str,
        default=None,
        choices=["zh", "en", "ja", "ko"],
        help="按语言过滤 / Filter by language",
    )
    voices_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出 / Disable colored output",
    )

    # templates命令 / templates command
    templates_parser = subparsers.add_parser(
        "templates",
        help="列出内置模板 / List built-in templates",
    )
    templates_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出 / Disable colored output",
    )

    # version命令 / version command
    version_parser = subparsers.add_parser(
        "version",
        help="显示版本信息 / Show version info",
    )
    version_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出 / Disable colored output",
    )

    return parser


def cmd_generate(args: argparse.Namespace) -> int:
    """执行generate命令 / Execute generate command

    Args:
        args: 命令行参数

    Returns:
        退出码（0成功，1失败）
        Exit code (0 success, 1 failure)
    """
    if not args.input:
        print("错误: 请指定输入源 (-i/--input)")
        print("Error: Please specify input source (-i/--input)")
        return 1

    from neuralcast.config import PodcastConfig
    from neuralcast.engine import PodcastEngine

    # 创建配置 / Create config
    config = PodcastConfig.from_args(args)

    # 验证配置 / Validate config
    errors = config.validate()
    if errors:
        print("配置错误 / Configuration errors:")
        for err in errors:
            print(f"  - {err}")
        return 1

    # 创建引擎 / Create engine
    engine = PodcastEngine(config)

    # 设置进度回调 / Set progress callback
    def progress_callback(stage: str, current: int, total: int) -> None:
        if args.no_color:
            print(f"  [{stage}] {current}/{total}")
        else:
            try:
                from rich.console import Console

                console = Console()
                console.print(
                    f"  [cyan][{stage}][/cyan] "
                    f"[green]{current}/{total}[/green]"
                )
            except ImportError:
                print(f"  [{stage}] {current}/{total}")

    engine.set_progress_callback(progress_callback)

    # 显示生成信息 / Show generation info
    if not args.no_color:
        try:
            from rich.console import Console
            from rich.panel import Panel

            console = Console()
            console.print(Panel(
                f"[bold]NeuralCast[/bold] - 播客生成中...\n"
                f"输入: {config.input_source}\n"
                f"模板: {config.template_name}\n"
                f"后端: {config.backend}\n"
                f"语言: {config.language}\n"
                f"格式: {config.output_format}",
                title="播客生成 / Podcast Generation",
                border_style="blue",
            ))
        except ImportError:
            print(f"\nNeuralCast - 播客生成中...")
            print(f"  输入: {config.input_source}")
            print(f"  模板: {config.template_name}")
            print(f"  后端: {config.backend}")
            print(f"  语言: {config.language}")
    else:
        print(f"\nNeuralCast - 播客生成中...")
        print(f"  输入: {config.input_source}")
        print(f"  模板: {config.template_name}")
        print(f"  后端: {config.backend}")
        print(f"  语言: {config.language}")

    # 运行异步生成 / Run async generation
    try:
        result = asyncio.run(engine.generate(config))

        # 显示结果 / Show result
        if not args.no_color:
            try:
                from rich.console import Console
                from rich.panel import Panel

                console = Console()
                console.print(Panel(
                    f"[bold green]生成完成！/ Generation complete![/bold green]\n"
                    f"输出文件: {result['output_path']}\n"
                    f"时长: {result.get('duration', 0):.1f}秒\n"
                    f"段落数: {result.get('segments_count', 0)}\n"
                    f"格式: {result.get('format', 'mp3')}",
                    title="生成结果 / Result",
                    border_style="green",
                ))
            except ImportError:
                print(f"\n生成完成！/ Generation complete!")
                print(f"  输出文件: {result['output_path']}")
                print(f"  时长: {result.get('duration', 0):.1f}秒")
        else:
            print(f"\n生成完成！/ Generation complete!")
            print(f"  输出文件: {result['output_path']}")
            print(f"  时长: {result.get('duration', 0):.1f}秒")

        if result.get("chapter_file"):
            print(f"  章节文件: {result['chapter_file']}")

        return 0

    except ValueError as e:
        print(f"错误: {e}")
        return 1
    except KeyboardInterrupt:
        print("\n已取消 / Cancelled")
        return 130
    except Exception as e:
        print(f"生成失败: {e}")
        return 1


async def _cmd_list_voices(args: argparse.Namespace) -> int:
    """执行list-voices命令（异步）/ Execute list-voices command (async)

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    from neuralcast.speaker import SpeakerManager

    manager = SpeakerManager()

    print(f"\n正在获取可用声音列表... / Fetching available voices...\n")

    # 尝试从Edge TTS获取在线声音列表
    # Try to fetch online voice list from Edge TTS
    voices = await manager.list_available_voices(args.language)

    if not voices:
        print("未找到可用声音 / No available voices found")
        return 1

    # 按语言分组显示 / Display grouped by language
    current_lang = ""
    for voice in voices:
        if voice.language != current_lang:
            current_lang = voice.language
            if not args.no_color:
                try:
                    from rich.console import Console

                    console = Console()
                    console.print(f"\n[bold cyan][{current_lang}][/bold cyan]")
                except ImportError:
                    print(f"\n[{current_lang}]")
            else:
                print(f"\n[{current_lang}]")

        gender_icon = {"male": "[M]", "female": "[F]", "neutral": "[N]"}
        icon = gender_icon.get(voice.gender, "[?]")

        if not args.no_color:
            try:
                from rich.console import Console

                console = Console()
                console.print(
                    f"  {icon} [green]{voice.id:<30}[/green] "
                    f"{voice.name:<15} ({voice.gender})"
                )
            except ImportError:
                print(f"  {icon} {voice.id:<30} {voice.name:<15} ({voice.gender})")
        else:
            print(f"  {icon} {voice.id:<30} {voice.name:<15} ({voice.gender})")

    print(f"\n共 {len(voices)} 个声音 / {len(voices)} voices total\n")
    return 0


def cmd_list_voices(args: argparse.Namespace) -> int:
    """执行list-voices命令 / Execute list-voices command

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    return asyncio.run(_cmd_list_voices(args))


def cmd_templates(args: argparse.Namespace) -> int:
    """执行templates命令 / Execute templates command

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    from neuralcast.templates import TemplateManager

    manager = TemplateManager()
    templates = manager.list_templates()

    if not args.no_color:
        try:
            from rich.console import Console
            from rich.table import Table

            console = Console()
            table = Table(
                title="内置播客模板 / Built-in Podcast Templates",
                show_header=True,
                header_style="bold cyan",
            )
            table.add_column("名称 / Name", style="green")
            table.add_column("显示名称 / Display Name")
            table.add_column("角色 / Roles")
            table.add_column("描述 / Description")

            for tmpl in templates:
                table.add_row(
                    tmpl.name,
                    tmpl.display_name,
                    ", ".join(tmpl.roles),
                    tmpl.description,
                )

            console.print(table)
        except ImportError:
            print("\n内置播客模板 / Built-in Podcast Templates:")
            print("-" * 60)
            for tmpl in templates:
                print(f"  名称: {tmpl.name}")
                print(f"  显示: {tmpl.display_name}")
                print(f"  角色: {', '.join(tmpl.roles)}")
                print(f"  描述: {tmpl.description}")
                print("-" * 60)
    else:
        print("\n内置播客模板 / Built-in Podcast Templates:")
        print("-" * 60)
        for tmpl in templates:
            print(f"  名称: {tmpl.name}")
            print(f"  显示: {tmpl.display_name}")
            print(f"  角色: {', '.join(tmpl.roles)}")
            print(f"  描述: {tmpl.description}")
            print("-" * 60)

    print()
    return 0


def cmd_version(args: argparse.Namespace) -> int:
    """执行version命令 / Execute version command

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    from neuralcast import __version__

    if not args.no_color:
        try:
            from rich.console import Console

            console = Console()
            console.print(
                f"\n[bold]NeuralCast[/bold] "
                f"[cyan]v{__version__}[/cyan]\n"
                f"轻量级本地AI播客自动化生成引擎\n"
                f"Lightweight Local AI Podcast Automation Engine\n"
            )
        except ImportError:
            print(f"\nNeuralCast v{__version__}")
            print("轻量级本地AI播客自动化生成引擎")
            print("Lightweight Local AI Podcast Automation Engine\n")
    else:
        print(f"\nNeuralCast v{__version__}")
        print("轻量级本地AI播客自动化生成引擎")
        print("Lightweight Local AI Podcast Automation Engine\n")

    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """CLI主入口 / CLI main entry point

    Args:
        argv: 命令行参数（None则使用sys.argv）

    Returns:
        退出码
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # 无命令时显示帮助 / Show help when no command
    if not args.command:
        parser.print_help()
        return 0

    # 分发命令 / Dispatch command
    command_handlers = {
        "generate": cmd_generate,
        "list-voices": cmd_list_voices,
        "templates": cmd_templates,
        "version": cmd_version,
    }

    handler = command_handlers.get(args.command)
    if handler:
        return handler(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
