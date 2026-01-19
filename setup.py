"""
Setup configuration for airtable_utils package.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "airtable_utils" / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="airtable_utils",
    version="2.0.0",
    description="Comprehensive Python library for Airtable automation, data quality, and base analysis",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/yourusername/airtable_utils",
    packages=find_packages(include=["airtable_utils", "airtable_utils.*"]),
    python_requires=">=3.8",
    install_requires=[
        "pyairtable>=2.1.0",
        "python-dotenv>=0.19.0",
        "requests>=2.28.0",
        "pyyaml>=6.0",
        "markdown>=3.5",
    ],
    extras_require={
        "pdf": ["weasyprint>=60.0"],
        "dev": ["pytest>=7.0.0", "black>=22.0.0", "flake8>=4.0.0"],
    },
    entry_points={
        "console_scripts": [
            "airtable-dedup=airtable_utils.scripts.run_deduplication:main",
            "airtable-stats=airtable_utils.scripts.run_table_stats:main",
            "airtable-schema=airtable_utils.scripts.run_schema_inspector:main",
            "airtable-links=airtable_utils.scripts.run_link_analyzer:main",
            "airtable-docs=airtable_utils.scripts.run_automation_documenter:main",
            "airtable-document-tables=airtable_utils.scripts.run_table_documenter:main",
            "airtable-action-plan=airtable_utils.scripts.run_action_plan_generator:main",
            "airtable-migration-plan=airtable_utils.scripts.run_migration_plan_generator:main",
            "airtable-md-to-pdf=airtable_utils.scripts.run_markdown_to_pdf:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
