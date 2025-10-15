# Create setup.py for installation
setup_content = '''"""
Setup script for Power Orchestrator
Intelligent Power Management System with NPU Acceleration
"""

from setuptools import setup, find_packages
import os

# Read the README file
def read_readme():
    try:
        with open("README.md", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "Power Orchestrator - Intelligent Power Management System"

# Read requirements
def read_requirements():
    try:
        with open("power_orchestrator/requirements.txt", "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    except FileNotFoundError:
        return [
            "psutil>=5.9.0",
            "numpy>=1.21.0",
            "scikit-learn>=1.3.0",
            "pandas>=1.5.0",
            "schedule>=1.2.0",
            "pywin32>=306",
            "wmi>=1.5.1",
        ]

setup(
    name="power-orchestrator",
    version="1.0.0",
    author="AI Power Management Team",
    author_email="contact@powerorchestrator.ai",
    description="Intelligent Power Management System with NPU Acceleration",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/powerorchestrator/power-orchestrator",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: System Administrators",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: System :: Hardware",
        "Topic :: System :: Monitoring",
        "Topic :: System :: Power (UPS)",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "npu": ["intel-npu-acceleration-library>=1.0.0"],
        "ml": ["torch>=2.0.0", "transformers>=4.30.0"],
        "gui": ["tkinter", "matplotlib>=3.7.0"],
        "dev": ["pytest>=7.0.0", "black>=23.0.0", "flake8>=6.0.0"],
    },
    entry_points={
        "console_scripts": [
            "power-orchestrator=power_orchestrator.main:main",
            "po=power_orchestrator.main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "power_orchestrator": [
            "data/*.json",
            "data/*.db",
            "models/*.py",
            "*.txt",
        ],
    },
    keywords="power management, NPU, AI, system optimization, thermal management, Windows",
    project_urls={
        "Bug Reports": "https://github.com/powerorchestrator/power-orchestrator/issues",
        "Documentation": "https://powerorchestrator.readthedocs.io/",
        "Source": "https://github.com/powerorchestrator/power-orchestrator",
    },
)
'''

with open("setup.py", "w") as f:
    f.write(setup_content)

print("Setup.py created!")