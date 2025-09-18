#!/bin/bash

# Tsukiuta Development Environment Setup Script
# This script sets up the complete development environment for the Tsukiuta project

set -e

echo "🌙 Setting up Tsukiuta Development Environment..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check Python version (3.9+)
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
python_major=$(echo $python_version | cut -d. -f1)
python_minor=$(echo $python_version | cut -d. -f2)

if [[ $python_major -lt 3 ]] || [[ $python_major -eq 3 && $python_minor -lt 9 ]]; then
    echo "❌ Python 3.9+ is required. Current version: $python_version"
    echo "   For Tsukiuta project compatibility"
    exit 1
fi

echo "✅ Python $python_version found"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install requirements
if [ -f "requirements.txt" ]; then
    echo "📚 Installing Python dependencies..."
    pip install -r requirements.txt
else
    echo "⚠️ requirements.txt not found, skipping Python dependencies"
fi

# Copy environment file if it doesn't exist
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
    echo "📄 Creating .env file from example..."
    cp .env.example .env
    echo "⚠️ Please edit .env file with your actual configuration values"
fi

# Create necessary directories
echo "📁 Creating project directories..."
mkdir -p data/raw
mkdir -p data/processed
mkdir -p data/annotated
mkdir -p models/base
mkdir -p models/reward
mkdir -p models/rlhf
mkdir -p logs
mkdir -p annotation_app/templates
mkdir -p annotation_app/static

# Set permissions for scripts
echo "🔧 Setting up permissions..."
find scripts -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true

# Check for required system dependencies
echo "🔍 Checking system dependencies..."

# Check for Node.js (if needed for frontend)
if command -v node &> /dev/null; then
    echo "✅ Node.js $(node --version) found"

    # Install npm dependencies if package.json exists
    if [ -f "package.json" ]; then
        echo "📦 Installing Node.js dependencies..."
        npm install
    fi
else
    echo "⚠️ Node.js not found (optional for frontend development)"
fi

# Check for Docker (optional)
if command -v docker &> /dev/null; then
    echo "✅ Docker $(docker --version | cut -d' ' -f3 | cut -d',' -f1) found"
else
    echo "⚠️ Docker not found (optional for containerization)"
fi

# Check for MeCab (for Japanese text processing)
if command -v mecab &> /dev/null; then
    echo "✅ MeCab found"
else
    echo "⚠️ MeCab not found (required for Japanese text analysis)"
    echo "   Install with: brew install mecab (macOS) or apt-get install mecab libmecab-dev (Ubuntu)"
fi

# Final setup steps
echo "✨ Running final setup steps..."

# Create initial config if it doesn't exist
if [ ! -f "config/settings.json" ]; then
    mkdir -p config
    echo '{"version": "1.0", "debug": false, "log_level": "INFO"}' > config/settings.json
    echo "📝 Created default config/settings.json"
fi

echo ""
echo "🎉 Tsukiuta環境セットアップ完了！"
echo ""
echo "次のステップ:"
echo "1. 仮想環境を有効化: source venv/bin/activate"
echo "2. 環境設定を編集: cp .env.example .env && nano .env"
echo "3. 環境チェック実行: python check_environment.py"
echo "4. テストデータ生成: make generate-data"
echo ""
echo "主要コマンド:"
echo "  make help           # 全コマンド表示"
echo "  make generate-data  # データ生成（Vertex AI）"
echo "  make annotation-app # 評価アプリ起動"
echo "  make train-rlhf     # RLHF学習"
echo "  make validate-575   # 5-7-5形式検証"
echo ""
echo "🌙 月歌生成の開発を始めましょう！"