"""
播客模板系统模块 / Podcast Template System Module

提供内置播客模板，定义说话人角色、段落分配规则、过渡语和背景音乐建议。
Provides built-in podcast templates defining speaker roles, segment assignment rules,
transitions, and background music suggestions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Transition:
    """过渡语 / Transition phrase

    用于在段落之间添加自然的过渡。
    Used to add natural transitions between segments.

    Attributes:
        text: 过渡语文本
        speaker: 说话人角色
        weight: 权重（用于随机选择时的概率）
    """

    text: str
    speaker: str = "host"
    weight: float = 1.0


@dataclass
class PodcastTemplate:
    """播客模板 / Podcast template

    定义播客的结构、说话人角色和过渡语。
    Defines podcast structure, speaker roles, and transitions.

    Attributes:
        name: 模板名称
        display_name: 显示名称
        description: 模板描述
        roles: 说话人角色列表
        segment_rules: 段落分配规则
        transitions: 过渡语列表
        opening: 开场白
        closing: 结束语
        bgm_suggestion: 背景音乐建议
        metadata: 额外元数据
    """

    name: str
    display_name: str = ""
    description: str = ""
    roles: List[str] = field(default_factory=list)
    segment_rules: Dict[str, Any] = field(default_factory=dict)
    transitions: List[Transition] = field(default_factory=list)
    opening: Optional[str] = None
    closing: Optional[str] = None
    bgm_suggestion: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_transition(self, language: str = "zh") -> Optional[Transition]:
        """获取随机过渡语 / Get a random transition

        Args:
            language: 语言（暂未使用，预留）

        Returns:
            随机选择的过渡语
            Randomly selected transition
        """
        if not self.transitions:
            return None

        import random

        weights = [t.weight for t in self.transitions]
        return random.choices(self.transitions, weights=weights, k=1)[0]


class TemplateManager:
    """模板管理器 / Template manager

    管理内置播客模板，支持模板查询和自定义模板。
    Manages built-in podcast templates, supports template querying and custom templates.

    Examples:
        >>> manager = TemplateManager()
        >>> template = manager.get_template("interview")
        >>> print(template.display_name)
    """

    def __init__(self):
        """初始化模板管理器 / Initialize template manager"""
        self._templates: Dict[str, PodcastTemplate] = {}
        self._init_builtin_templates()

    def _init_builtin_templates(self) -> None:
        """初始化内置模板 / Initialize built-in templates"""
        # 访谈播客模板 / Interview podcast template
        self._templates["interview"] = PodcastTemplate(
            name="interview",
            display_name="访谈播客 / Interview Podcast",
            description="主持人与嘉宾交替对话，适合深度讨论和人物访谈",
            roles=["host", "guest"],
            segment_rules={
                "header": "host",  # 标题由主持人朗读
                "paragraph": "alternate",  # 段落交替分配
                "list": "guest",  # 列表由嘉宾讲解
                "quote": "host",  # 引用由主持人朗读
                "break": "host",  # 分隔处由主持人过渡
            },
            transitions=[
                Transition("接下来让我们深入了解一下。", "host"),
                Transition("这是一个很好的问题，让我来分享一下我的看法。", "guest"),
                Transition("非常感谢你的分享，那我们继续下一个话题。", "host"),
                Transition("没错，我完全同意你的观点。", "guest"),
                Transition("让我们换个角度来看这个问题。", "host"),
                Transition("好的，让我们来谈谈下一个话题。", "host"),
                Transition("这确实是一个值得深入探讨的话题。", "guest"),
            ],
            opening="大家好，欢迎收听本期节目。今天我们邀请到了一位特别的嘉宾，让我们一起听听他的故事。",
            closing="感谢大家收听本期节目，我们下期再见！",
            bgm_suggestion="轻柔的爵士乐或钢琴曲",
        )

        # 故事播客模板 / Story podcast template
        self._templates["story"] = PodcastTemplate(
            name="story",
            display_name="故事播客 / Story Podcast",
            description="旁白主导的故事叙述，适合讲故事和有声书风格",
            roles=["narrator"],
            segment_rules={
                "header": "narrator",
                "paragraph": "narrator",
                "list": "narrator",
                "quote": "narrator",
                "break": "narrator",
            },
            transitions=[
                Transition("故事还在继续...", "narrator"),
                Transition("时间来到了...", "narrator"),
                Transition("让我们回到故事的开始。", "narrator"),
                Transition("就在这时...", "narrator"),
            ],
            opening="欢迎来到今天的故事时间，请找一个舒适的角落，让我们一起进入故事的世界。",
            closing="故事讲完了，希望你喜欢。我们下次再见。",
            bgm_suggestion="轻柔的环境音乐或古典乐",
        )

        # 新闻播客模板 / News podcast template
        self._templates["news"] = PodcastTemplate(
            name="news",
            display_name="新闻播客 / News Podcast",
            description="新闻主播与记者配合，适合新闻播报和资讯类内容",
            roles=["anchor", "reporter"],
            segment_rules={
                "header": "anchor",
                "paragraph": "anchor",
                "list": "reporter",
                "quote": "reporter",
                "break": "anchor",
            },
            transitions=[
                Transition("下面请看详细报道。", "anchor"),
                Transition("好的主持人，我现在在现场为您报道。", "reporter"),
                Transition("感谢前方记者的报道。", "anchor"),
                Transition("接下来是下一条新闻。", "anchor"),
                Transition("以上就是本条新闻的全部内容。", "reporter"),
            ],
            opening="各位听众朋友们大家好，欢迎收听今日新闻播报。",
            closing="以上就是今天的全部新闻内容，感谢收听。",
            bgm_suggestion="正式的新闻背景音乐",
        )

        # 科技播客模板 / Tech podcast template
        self._templates["tech"] = PodcastTemplate(
            name="tech",
            display_name="科技播客 / Tech Podcast",
            description="主持人与专家讨论科技话题，适合技术分享和科技评论",
            roles=["host", "expert"],
            segment_rules={
                "header": "host",
                "paragraph": "alternate",
                "list": "expert",
                "quote": "expert",
                "break": "host",
            },
            transitions=[
                Transition("让我们从技术角度来看这个问题。", "host"),
                Transition("从技术实现上来说，这涉及到...", "expert"),
                Transition("这个技术趋势非常值得关注。", "host"),
                Transition("让我来详细解释一下背后的原理。", "expert"),
                Transition("好的，那我们来聊聊实际应用场景。", "host"),
                Transition("在实际工程中，我们需要考虑...", "expert"),
            ],
            opening="大家好，欢迎收听科技前沿。今天我们要聊一个非常有趣的技术话题。",
            closing="感谢收听科技前沿，如果你喜欢我们的节目，请不要忘记订阅。我们下期再见！",
            bgm_suggestion="电子音乐或科技感背景音乐",
        )

        # 单人播客模板 / Solo podcast template
        self._templates["solo"] = PodcastTemplate(
            name="solo",
            display_name="单人播客 / Solo Podcast",
            description="单人主持，适合个人观点分享和随笔",
            roles=["host"],
            segment_rules={
                "header": "host",
                "paragraph": "host",
                "list": "host",
                "quote": "host",
                "break": "host",
            },
            transitions=[
                Transition("让我们继续。", "host"),
                Transition("接下来我想说的是...", "host"),
                Transition("换个话题。", "host"),
            ],
            opening="大家好，欢迎收听我的播客。",
            closing="今天的分享就到这里，谢谢大家的收听，我们下次见！",
            bgm_suggestion="轻松的背景音乐",
        )

    def get_template(self, name: str) -> Optional[PodcastTemplate]:
        """获取指定模板 / Get specified template

        Args:
            name: 模板名称

        Returns:
            模板对象，未找到则返回None
            Template object, None if not found
        """
        return self._templates.get(name)

    def list_templates(self) -> List[PodcastTemplate]:
        """列出所有可用模板 / List all available templates

        Returns:
            模板列表
            List of templates
        """
        return list(self._templates.values())

    def get_template_names(self) -> List[str]:
        """获取所有模板名称 / Get all template names

        Returns:
            模板名称列表
            List of template names
        """
        return list(self._templates.keys())

    def add_template(self, template: PodcastTemplate) -> None:
        """添加自定义模板 / Add custom template

        Args:
            template: 模板对象
        """
        self._templates[template.name] = template

    def remove_template(self, name: str) -> bool:
        """移除模板 / Remove template

        Args:
            name: 模板名称

        Returns:
            是否成功移除
            Whether successfully removed
        """
        if name in self._templates:
            del self._templates[name]
            return True
        return False

    def assign_speaker(
        self,
        template_name: str,
        segment_type: str,
        segment_index: int,
    ) -> str:
        """根据模板规则分配说话人 / Assign speaker based on template rules

        Args:
            template_name: 模板名称
            segment_type: 段落类型
            segment_index: 段落索引

        Returns:
            分配的说话人角色
            Assigned speaker role
        """
        template = self.get_template(template_name)
        if not template:
            return "host"

        rule = template.segment_rules.get(segment_type, "host")

        if rule == "alternate":
            # 交替分配给不同角色 / Alternate between different roles
            roles = template.roles
            if len(roles) > 1:
                return roles[segment_index % len(roles)]
            return roles[0] if roles else "host"

        return rule

    def __repr__(self) -> str:
        return f"TemplateManager(templates={len(self._templates)})"

    def __len__(self) -> int:
        return len(self._templates)
