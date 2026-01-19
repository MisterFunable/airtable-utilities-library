.PHONY: help install install-dev install-pdf clean test lint format schema links stats analyze docs document-tables action-plan migration-plan reports-to-pdf full-report

# Default target
help:
	@echo "Airtable Analysis Tool - Available Commands"
	@echo "==========================================="
	@echo ""
	@echo "Setup & Installation:"
	@echo "  make install        Install package in development mode"
	@echo "  make install-dev    Install with development dependencies"
	@echo "  make install-pdf    Install with PDF support"
	@echo ""
	@echo "Analysis Commands:"
	@echo "  make schema         Generate schema and field analysis"
	@echo "  make links          Analyze link fields for issues"
	@echo "  make stats          Generate table usage statistics"
	@echo "  make analyze        Run complete base analysis"
	@echo "  make docs           Generate automation documentation"
	@echo ""
	@echo "Reporting & Planning:"
	@echo "  make document-tables     Generate detailed table documentation"
	@echo "  make action-plan         Generate prioritized action plan from CSV analysis"
	@echo "  make migration-plan      Generate migration plan (set SOURCE and TARGET vars)"
	@echo "  make reports-to-pdf      Convert all markdown reports to PDF"
	@echo "  make full-report         Run complete workflow: analyze + document + plans + PDF"
	@echo ""
	@echo "Development:"
	@echo "  make clean          Remove build artifacts and cache"
	@echo "  make test           Run tests"
	@echo "  make lint           Run code linting"
	@echo "  make format         Format code with black"
	@echo ""
	@echo "Utilities:"
	@echo "  make env            Create .env from template"
	@echo "  make clean-reports  Remove generated reports"

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

install-pdf:
	pip install -e ".[pdf]"

# Setup
env:
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created .env file. Please edit it with your credentials."; \
	else \
		echo ".env file already exists."; \
	fi

# Analysis commands
schema:
	airtable-schema --output reports/schema --print-links

links:
	airtable-links --output reports/link_analysis --print-issues

stats:
	airtable-stats --output reports/usage.csv

analyze:
	@echo "Running complete base analysis..."
	python airtable_utils/examples/analyze_base.py

docs:
	airtable-docs

# Reporting & Planning commands
document-tables:
	@echo "Generating table documentation..."
	@if [ -z "$(TABLES)" ]; then \
		airtable-document-tables; \
	else \
		airtable-document-tables --tables $(TABLES); \
	fi
	@echo "✓ Table documentation generated in reports/tables/"

action-plan:
	@echo "Generating action plan from CSV analysis..."
	airtable-action-plan --pdf
	@echo "✓ Action plan generated: reports/ACTION_PLAN.md and reports/ACTION_PLAN.pdf"

migration-plan:
	@if [ -z "$(SOURCE)" ] || [ -z "$(TARGET)" ]; then \
		echo "Error: Please specify SOURCE and TARGET tables."; \
		echo "Usage: make migration-plan SOURCE='Source Table' TARGET='Target Table'"; \
		exit 1; \
	fi
	@echo "Generating migration plan: $(SOURCE) → $(TARGET)"
	airtable-migration-plan --source "$(SOURCE)" --target "$(TARGET)" --pdf
	@echo "✓ Migration plan generated in reports/"

reports-to-pdf:
	@echo "Converting markdown reports to PDF..."
	@if [ -f reports/ACTION_PLAN.md ]; then \
		airtable-md-to-pdf reports/ACTION_PLAN.md; \
		echo "  ✓ ACTION_PLAN.pdf"; \
	fi
	@if [ -f reports/schema_fields.csv ]; then \
		echo "  Note: CSV files are not converted to PDF"; \
	fi
	@for file in reports/*_MIGRATION_PLAN.md; do \
		if [ -f "$$file" ]; then \
			airtable-md-to-pdf "$$file"; \
			echo "  ✓ $$(basename $$file .md).pdf"; \
		fi; \
	done
	@echo "✓ All markdown reports converted to PDF"

full-report:
	@echo "Running complete reporting workflow..."
	@echo ""
	@echo "Step 1/5: Schema analysis..."
	@$(MAKE) schema
	@echo ""
	@echo "Step 2/5: Link analysis..."
	@$(MAKE) links
	@echo ""
	@echo "Step 3/5: Usage statistics..."
	@$(MAKE) stats
	@echo ""
	@echo "Step 4/5: Generating action plan..."
	@$(MAKE) action-plan
	@echo ""
	@echo "Step 5/5: Converting to PDF..."
	@$(MAKE) reports-to-pdf
	@echo ""
	@echo "=========================================="
	@echo "✓ Complete reporting workflow finished!"
	@echo "=========================================="
	@echo ""
	@echo "Generated files:"
	@echo "  - reports/schema_fields.csv"
	@echo "  - reports/schema_links.csv"
	@echo "  - reports/link_analysis_usage.csv"
	@echo "  - reports/link_analysis_duplicates.csv"
	@echo "  - reports/link_analysis_unused.csv"
	@echo "  - reports/usage.csv"
	@echo "  - reports/ACTION_PLAN.md"
	@echo "  - reports/ACTION_PLAN.pdf"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Review reports/ACTION_PLAN.pdf"
	@echo "  2. Generate table docs: make document-tables TABLES='Table1 Table2'"
	@echo "  3. Create migration plan: make migration-plan SOURCE='Table A' TARGET='Table B'"

# Development
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .eggs/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.py,cover" -delete
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/

clean-reports:
	rm -f reports/*.csv
	rm -f reports/*.pdf
	rm -rf reports/tables/

test:
	pytest

lint:
	flake8 airtable_utils/

format:
	black airtable_utils/
