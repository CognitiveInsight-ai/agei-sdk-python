from setuptools import setup, find_packages
import os

# Read README for long description
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read version from version.py
version = {}
with open(os.path.join("agei_sdk", "version.py"), "r") as f:
    exec(f.read(), version)

setup(
    name="agei-sdk",
    version=version["__version__"],
    author="CognitiveInsight LLC",
    author_email="founder@cognitiveinsight.ai",
    description="Official Python SDK for AI Governance Evidence Infrastructure (AGEI)",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/CognitiveInsight-ai/agei-sdk-python",
    license="Apache-2.0",
    packages=find_packages(include=["agei_sdk", "agei_sdk.*"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.28.0",
        "python-dotenv>=0.19.0",
        "pydantic>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.990",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/CognitiveInsight-ai/agei-sdk-python/issues",
        "Discussions": "https://github.com/CognitiveInsight-ai/agei-sdk-python/discussions",
        "Source": "https://github.com/CognitiveInsight-ai/agei-sdk-python",
        "Documentation": "https://agei.cognitiveinsight.ai/python-sdk",
        "API Reference": "https://agei.cognitiveinsight.ai/api-documentation",
    },
)
