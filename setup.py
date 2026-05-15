"""
NeuralCast - 轻量级本地AI播客自动化生成引擎
NeuralCast - Lightweight Local AI Podcast Automation Engine

安装脚本 / Setup script
"""

from setuptools import setup, find_packages

setup(
    name="neuralcast",
    version="0.1.0",
    description="NeuralCast - 轻量级本地AI播客自动化生成引擎",
    long_description=open("README.md", "r", encoding="utf-8").read()
    if __import__("os").path.exists("README.md")
    else "",
    long_description_content_type="text/markdown",
    author="NeuralCast Team",
    license="MIT",
    python_requires=">=3.8",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "edge-tts>=6.1.0",
        "pyttsx3>=2.90",
    ],
    extras_require={
        "rich": ["rich>=13.0.0"],
        "audio": ["pydub>=0.25.1"],
        "full": [
            "rich>=13.0.0",
            "pydub>=0.25.1",
        ],
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "neuralcast=neuralcast.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
    ],
)
