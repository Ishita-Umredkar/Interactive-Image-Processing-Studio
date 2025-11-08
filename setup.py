"""
Setup script for Interactive Image Processing Studio
Optional: Use for packaging or installation automation
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="interactive-image-processing-studio",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A modular desktop application for interactive image processing",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/image-processing-studio",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Multimedia :: Graphics :: Editors",
        "Topic :: Scientific/Engineering :: Image Processing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "PyQt6>=6.6.0",
        "opencv-python>=4.8.0",
        "numpy>=1.24.0",
    ],
    entry_points={
        "console_scripts": [
            "image-studio=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "examples": ["*.json"],
    },
)