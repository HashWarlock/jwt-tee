# Makefile for Dstack JWT Example Repository

.PHONY: help setup install test clean run-examples

# Default target
help: ## Show this help message
	@echo "Dstack JWT Example Repository"
	@echo "============================="
	@echo ""
	@echo "Available targets:"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Run full setup (install dependencies, create venv, etc.)
	@echo "🚀 Running setup..."
	@python3 -m venv venv || true
	@. venv/bin/activate && pip install --upgrade pip
	@. venv/bin/activate && pip install -r requirements.txt
	@chmod +x scripts/*.sh

install: ## Install Python dependencies only
	@echo "📦 Installing Python dependencies..."
	@. venv/bin/activate && pip install -r requirements.txt

test: ## Run all tests
	@echo "🧪 Running tests..."
	@. venv/bin/activate && python scripts/test_api.py

generate-jwt: ## Generate a basic JWT token
	@echo "🎫 Generating JWT token..."
	@. venv/bin/activate && python scripts/generate_jwt.py

run-examples: ## Run all examples
	@echo "📋 Running examples..."
	@. venv/bin/activate && python examples/simple_usage.py

clean: ## Clean up generated files
	@echo "🧹 Cleaning up..."
	@rm -rf venv __pycache__ .pytest_cache *.egg-info
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
