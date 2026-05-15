# NeuralCast

NeuralCast - 轻量级本地AI播客自动化生成引擎

Lightweight Local AI Podcast Automation Engine

## 功能特性 / Features

- 多说话人播客生成 / Multi-speaker podcast generation
- Markdown/文本/URL内容解析 / Markdown/text/URL content parsing
- Edge TTS + Pyttsx3 双后端 / Dual TTS backend
- 背景音乐混合 / Background music mixing
- 章节标记管理 / Chapter marker management
- 内置播客模板 / Built-in podcast templates
- 多语言支持（中/英/日/韩）/ Multi-language support (ZH/EN/JA/KO)

## 安装 / Installation

```bash
pip install -e .
```

或安装全部依赖 / Or install with all dependencies:

```bash
pip install -e ".[full]"
```

## 快速开始 / Quick Start

```bash
# 从Markdown文件生成播客 / Generate podcast from Markdown file
neuralcast generate -i article.md -o podcast.mp3

# 使用访谈模板 / Use interview template
neuralcast generate -i article.md -t interview -o podcast.mp3

# 添加背景音乐 / Add background music
neuralcast generate -i article.md -b bgm.mp3 -o podcast.mp3

# 自定义声音映射 / Custom voice mapping
neuralcast generate -i article.md -v "host:zh-CN-YunxiNeural,guest:zh-CN-XiaoyiNeural"

# 列出可用声音 / List available voices
neuralcast list-voices -l zh

# 查看内置模板 / View built-in templates
neuralcast templates

# 查看版本 / Show version
neuralcast version
```

## 许可证 / License

MIT License
