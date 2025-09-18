# Tsukiuta Project Makefile
# Provides convenient commands for development, testing, and deployment

.PHONY: help install setup clean test lint format run build deploy docker docs

# Default target
.DEFAULT_GOAL := help

# Variables
PYTHON := python3
PIP := pip
VENV := venv
VENV_BIN := $(VENV)/bin
PYTHON_VENV := $(VENV_BIN)/python
PIP_VENV := $(VENV_BIN)/pip

# Colors for output
BLUE := \033[36m
GREEN := \033[32m
YELLOW := \033[33m
RED := \033[31m
RESET := \033[0m

help: ## Show this help message
	@echo "$(BLUE)Tsukiuta Project Commands:$(RESET)"
	@echo ""
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  $(GREEN)%-15s$(RESET) %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo ""
	@echo "$(YELLOW)Examples:$(RESET)"
	@echo "  make setup     # Initial project setup"
	@echo "  make run       # Start development server"
	@echo "  make test      # Run all tests"
	@echo "  make docker    # Build and run with Docker"

# ===================
# Setup and Installation
# ===================

setup: ## Complete project setup (run this first)
	@echo "$(BLUE)🌙 Setting up Tsukiuta project...$(RESET)"
	@chmod +x setup_environment.sh
	@./setup_environment.sh
	@echo "$(GREEN)✅ Setup complete!$(RESET)"

install: setup ## Alias for setup

venv: ## Create virtual environment
	@if [ ! -d "$(VENV)" ]; then \
		echo "$(BLUE)📦 Creating virtual environment...$(RESET)"; \
		$(PYTHON) -m venv $(VENV); \
	fi
	@echo "$(GREEN)✅ Virtual environment ready$(RESET)"

requirements: venv ## Install Python dependencies
	@echo "$(BLUE)📚 Installing dependencies...$(RESET)"
	@$(VENV_BIN)/pip install --upgrade pip
	@$(VENV_BIN)/pip install -r requirements.txt
	@echo "$(GREEN)✅ Dependencies installed$(RESET)"

dev-requirements: requirements ## Install development dependencies
	@echo "$(BLUE)🔧 Installing development dependencies...$(RESET)"
	@$(PIP_VENV) install pytest pytest-asyncio pytest-cov black flake8 mypy isort
	@echo "$(GREEN)✅ Development dependencies installed$(RESET)"

# ===================
# Development
# ===================

run: ## Start development server
	@echo "$(BLUE)🚀 Starting Tsukiuta API server...$(RESET)"
	@$(PYTHON_VENV) main.py serve --dev
	@echo "$(GREEN)✅ Development server started$(RESET)"

run-prod: ## Start production server
	@echo "$(BLUE)🚀 Starting Tsukiuta production server...$(RESET)"
	@$(PYTHON_VENV) main.py serve --prod
	@echo "$(GREEN)✅ Production server started$(RESET)"

streamlit: ## Start Streamlit evaluation app
	@echo "$(BLUE)🌙 Starting Streamlit app...$(RESET)"
	@$(PYTHON_VENV) -m streamlit run annotation_app/app.py

shell: ## Start interactive Python shell
	@echo "$(BLUE)🐍 Starting Python shell...$(RESET)"
	@$(PYTHON_VENV)

jupyter: ## Start Jupyter notebook for data analysis
	@echo "$(BLUE)📓 Starting Jupyter notebook...$(RESET)"
	@$(PIP_VENV) install jupyter
	@$(VENV_BIN)/jupyter notebook notebooks/

# ===================
# Code Quality
# ===================

lint: ## Run code linting
	@echo "$(BLUE)🔍 Running linting checks...$(RESET)"
	@$(VENV_BIN)/flake8 src tests --max-line-length=100 --ignore=E203,W503
	@$(VENV_BIN)/mypy src --ignore-missing-imports
	@echo "$(GREEN)✅ Linting complete$(RESET)"

format: ## Format code with Black and isort
	@echo "$(BLUE)🎨 Formatting code...$(RESET)"
	@$(VENV_BIN)/black src tests --line-length=100
	@$(VENV_BIN)/isort src tests --profile black
	@echo "$(GREEN)✅ Code formatted$(RESET)"

check: format lint test-mecab ## Run all code quality checks
	@echo "$(GREEN)✅ All quality checks passed$(RESET)"

# ===================
# Testing
# ===================

test: ## Run all tests
	@echo "$(BLUE)🧪 Running tests...$(RESET)"
	@$(PYTHON_VENV) -m pytest tests/ -v --cov=src --cov-report=term-missing
	@echo "$(GREEN)✅ Tests completed$(RESET)"

test-unit: ## Run unit tests only
	@echo "$(BLUE)🧪 Running unit tests...$(RESET)"
	@$(PYTHON_VENV) -m pytest tests/unit/ -v

test-integration: ## Run integration tests only
	@echo "$(BLUE)🧪 Running integration tests...$(RESET)"
	@$(PYTHON_VENV) -m pytest tests/integration/ -v

test-watch: ## Run tests in watch mode
	@echo "$(BLUE)👀 Running tests in watch mode...$(RESET)"
	@$(PYTHON_VENV) -m pytest tests/ -v --cov=src -f

test-mecab: ## Test MeCab functionality
	@echo "$(BLUE)🗾 Testing MeCab Japanese processing...$(RESET)"
	@$(PYTHON_VENV) -c "import MeCab; print('✅ MeCab working')"
	@$(PYTHON_VENV) tests/test_mecab.py

coverage: ## Generate test coverage report
	@echo "$(BLUE)📊 Generating coverage report...$(RESET)"
	@$(PYTHON_VENV) -m pytest tests/ --cov=src --cov-report=html
	@echo "$(GREEN)✅ Coverage report generated in htmlcov/$(RESET)"

# ===================
# Database
# ===================

db-init: ## Initialize database
	@echo "$(BLUE)🗄️ Initializing database...$(RESET)"
	@$(PYTHON_VENV) -c "from src.database import init_db; init_db()"
	@echo "$(GREEN)✅ Database initialized$(RESET)"

db-migrate: ## Run database migrations
	@echo "$(BLUE)🗄️ Running database migrations...$(RESET)"
	@$(VENV_BIN)/alembic upgrade head
	@echo "$(GREEN)✅ Migrations completed$(RESET)"

db-reset: ## Reset database (WARNING: This will delete all data)
	@echo "$(RED)⚠️ This will delete all database data!$(RESET)"
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ]
	@$(PYTHON_VENV) -c "from src.database import reset_db; reset_db()"
	@echo "$(GREEN)✅ Database reset$(RESET)"

# ===================
# Data Generation & Training
# ===================

generate-data: ## Generate training data using Vertex AI
	@echo "$(BLUE)📊 Generating Tsukiuta training data...$(RESET)"
	@$(PYTHON_VENV) main.py generate-data --num-samples 1000
	@echo "$(GREEN)✅ Data generation completed$(RESET)"

annotation-app: ## Launch human evaluation app
	@echo "$(BLUE)📝 Starting evaluation application...$(RESET)"
	@$(PYTHON_VENV) main.py annotation-app
	@echo "$(GREEN)✅ Annotation app started$(RESET)"

train-rlhf: ## Start RLHF training
	@echo "$(BLUE)🎓 Starting RLHF training...$(RESET)"
	@$(PYTHON_VENV) main.py train-rlhf
	@echo "$(GREEN)✅ RLHF training completed$(RESET)"

validate-575: ## Validate 5-7-5 format of generated data
	@echo "$(BLUE)🔍 Validating 5-7-5 syllable format...$(RESET)"
	@$(PYTHON_VENV) scripts/validate_syllables.py
	@echo "$(GREEN)✅ Validation completed$(RESET)"

# ===================
# Docker
# ===================

docker-build: ## Build Docker image
	@echo "$(BLUE)🐳 Building Docker image...$(RESET)"
	@docker build -t tsukiuta:latest .
	@echo "$(GREEN)✅ Docker image built$(RESET)"

docker-run: docker-build ## Run application in Docker
	@echo "$(BLUE)🐳 Running Tsukiuta in Docker...$(RESET)"
	@docker run -p 8000:8000 --env-file .env tsukiuta:latest

docker-compose: ## Run with Docker Compose
	@echo "$(BLUE)🐳 Starting services with Docker Compose...$(RESET)"
	@docker-compose up -d
	@echo "$(GREEN)✅ Services started$(RESET)"

docker-stop: ## Stop Docker Compose services
	@echo "$(BLUE)🐳 Stopping Docker services...$(RESET)"
	@docker-compose down
	@echo "$(GREEN)✅ Services stopped$(RESET)"

# ===================
# Documentation
# ===================

docs: ## Generate documentation
	@echo "$(BLUE)📚 Generating documentation...$(RESET)"
	@$(PIP_VENV) install sphinx sphinx-rtd-theme
	@cd docs && $(VENV_BIN)/sphinx-build -b html . _build/html
	@echo "$(GREEN)✅ Documentation generated in docs/_build/html$(RESET)"

docs-serve: docs ## Serve documentation locally
	@echo "$(BLUE)📚 Serving documentation...$(RESET)"
	@cd docs/_build/html && $(PYTHON_VENV) -m http.server 8080

api-docs: ## Generate API documentation
	@echo "$(BLUE)📖 API documentation available at: http://localhost:8000/docs$(RESET)"

# ===================
# Deployment
# ===================

build: ## Build application for production
	@echo "$(BLUE)🏗️ Building for production...$(RESET)"
	@$(PYTHON_VENV) setup.py build
	@echo "$(GREEN)✅ Build completed$(RESET)"

deploy-staging: ## Deploy to staging environment
	@echo "$(BLUE)🚀 Deploying to staging...$(RESET)"
	@echo "$(YELLOW)⚠️ Implement your staging deployment script here$(RESET)"

deploy-prod: ## Deploy to production environment
	@echo "$(RED)⚠️ Production deployment$(RESET)"
	@read -p "Are you sure you want to deploy to production? [y/N] " confirm && [ "$$confirm" = "y" ]
	@echo "$(BLUE)🚀 Deploying to production...$(RESET)"
	@echo "$(YELLOW)⚠️ Implement your production deployment script here$(RESET)"

# ===================
# Cleanup
# ===================

clean: ## Clean temporary files and caches
	@echo "$(BLUE)🧹 Cleaning up...$(RESET)"
	@find . -type f -name "*.pyc" -delete
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@rm -rf .pytest_cache
	@rm -rf .coverage
	@rm -rf htmlcov
	@rm -rf dist
	@rm -rf build
	@rm -rf temp/*
	@echo "$(GREEN)✅ Cleanup completed$(RESET)"

clean-all: clean ## Clean everything including virtual environment
	@echo "$(BLUE)🧹 Deep cleaning (including virtual environment)...$(RESET)"
	@rm -rf $(VENV)
	@rm -rf logs/*
	@echo "$(GREEN)✅ Deep cleanup completed$(RESET)"

# ===================
# Utilities
# ===================

logs: ## Show application logs
	@echo "$(BLUE)📋 Showing logs...$(RESET)"
	@tail -f logs/tsukiuta.log 2>/dev/null || echo "$(YELLOW)No logs found. Start the application first.$(RESET)"

status: ## Show system status
	@echo "$(BLUE)📊 System Status:$(RESET)"
	@echo "Python: $$($(PYTHON) --version 2>&1)"
	@echo "Virtual Environment: $$(if [ -d $(VENV) ]; then echo '✅ Active'; else echo '❌ Not found'; fi)"
	@echo "Dependencies: $$(if [ -f requirements.txt ]; then echo '✅ Found'; else echo '❌ Missing'; fi)"
	@echo "Environment: $$(if [ -f .env ]; then echo '✅ Configured'; else echo '⚠️ Using .env.example'; fi)"
	@echo "Database: $$(if [ -f tsukiuta.db ]; then echo '✅ SQLite ready'; else echo '⚠️ Not initialized'; fi)"

info: ## Show project information
	@echo "$(BLUE)🌙 Tsukiuta Project Information:$(RESET)"
	@echo "Version: 1.0.0"
	@echo "Description: AI-powered 5-7-5 Tsukiuta generation with RLHF"
	@echo "Python: $$($(PYTHON) --version 2>&1)"
	@echo "Dependencies: $$(wc -l < requirements.txt | tr -d ' ') packages"
	@echo ""
	@echo "$(BLUE)Quick Start:$(RESET)"
	@echo "1. make setup           # Initial setup"
	@echo "2. make generate-data   # Generate training data"
	@echo "3. make annotation-app  # Start evaluation interface"
	@echo "4. make train-rlhf      # Train with human feedback"
	@echo ""
	@echo "$(BLUE)Project Goals:$(RESET)"
	@echo "• 15,000 training samples"
	@echo "• >95% 5-7-5 format compliance"
	@echo "• <10s response time"
	@echo "• Human evaluation score >7.5/10"

# Force certain targets to always run
.PHONY: logs status info