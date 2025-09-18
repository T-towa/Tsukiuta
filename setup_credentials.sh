#!/bin/bash

# Google Cloud認証設定スクリプト
echo "🔐 Google Cloud認証設定"
echo "======================================="

# プロジェクトIDの入力
read -p "Google Cloud Project ID を入力してください: " PROJECT_ID
if [ -z "$PROJECT_ID" ]; then
    echo "❌ プロジェクトIDが入力されませんでした"
    exit 1
fi

# 認証ファイルのパス確認
CREDENTIALS_PATH="./credentials/service-account.json"
if [ ! -f "$CREDENTIALS_PATH" ]; then
    echo "⚠️  認証ファイルが見つかりません: $CREDENTIALS_PATH"
    echo "📝 Google Cloud Consoleからダウンロードしたservice-account.jsonを"
    echo "   credentials/フォルダに配置してください"
    exit 1
fi

# .envファイルの更新
echo "📝 .envファイルを更新中..."

# プロジェクトIDの更新
sed -i.backup "s/GCP_PROJECT_ID=your-project-id/GCP_PROJECT_ID=$PROJECT_ID/" .env

# 認証ファイルパスの更新
sed -i.backup "s|GOOGLE_APPLICATION_CREDENTIALS=path/to/your/credentials.json|GOOGLE_APPLICATION_CREDENTIALS=$CREDENTIALS_PATH|" .env

# セキュリティキーの生成
RANDOM_KEY=$(openssl rand -hex 32)
sed -i.backup "s/SECRET_KEY=your-secret-key-change-in-production/SECRET_KEY=$RANDOM_KEY/" .env

echo "✅ 設定完了!"
echo ""
echo "📋 設定内容:"
echo "  - Project ID: $PROJECT_ID"
echo "  - Credentials: $CREDENTIALS_PATH"
echo "  - Secret Key: [生成済み]"
echo ""
echo "🧪 認証テストを実行しますか？ (y/n)"
read -p "> " TEST_AUTH

if [ "$TEST_AUTH" = "y" ] || [ "$TEST_AUTH" = "Y" ]; then
    echo "🔍 認証テスト実行中..."
    source venv/bin/activate
    python -c "
import os
from dotenv import load_dotenv
from google.cloud import aiplatform

load_dotenv()

try:
    # Vertex AI初期化テスト
    aiplatform.init(
        project=os.getenv('GCP_PROJECT_ID'),
        location=os.getenv('GCP_REGION')
    )
    print('✅ Google Cloud認証成功!')
    print(f'📍 Project: {os.getenv(\"GCP_PROJECT_ID\")}')
    print(f'🌏 Region: {os.getenv(\"GCP_REGION\")}')
except Exception as e:
    print(f'❌ 認証エラー: {e}')
    print('🔧 認証情報を確認してください')
"
fi

echo ""
echo "🚀 次のステップ:"
echo "  1. 仮想環境をアクティベート: source venv/bin/activate"
echo "  2. アプリケーション起動: python main.py"
echo "  3. Streamlit UI起動: streamlit run annotation_app/streamlit_app.py"