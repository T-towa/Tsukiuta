#!/bin/bash

# Google Cloud CLI認証ヘルパースクリプト
echo "🔐 Google Cloud CLI認証"
echo "======================================="

echo "📱 1. 以下のURLをブラウザで開いてください:"
echo ""
echo "https://accounts.google.com/o/oauth2/auth?response_type=code&client_id=764086051850-6qr4p6gpi6hn506pt8ejuq83di341hur.apps.googleusercontent.com&redirect_uri=https%3A%2F%2Fsdk.cloud.google.com%2Fapplicationdefaultauthcode.html&scope=openid+https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fuserinfo.email+https%3A%2F%2Fwww.googleapis.com%2Fcloud-platform+https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fsqlservice.login&state=7WiP07r4DQdV9BugOu9XWoi4eLQKCY&prompt=consent&token_usage=remote&access_type=offline&code_challenge=BW54t-F8rbnAriHdgHhCvSsTCP47hM6Y1AGKALLON_4&code_challenge_method=S256"
echo ""
echo "📝 2. 認証後に表示されるコードを入力してください:"
read -p "認証コード: " AUTH_CODE

echo ""
echo "🔄 認証を完了しています..."

# 認証コードを使って認証完了
echo "$AUTH_CODE" | ~/google-cloud-sdk/bin/gcloud auth application-default login --no-launch-browser

echo ""
echo "✅ 認証完了！"
echo ""

# プロジェクト設定
echo "📋 利用可能なプロジェクト一覧:"
~/google-cloud-sdk/bin/gcloud projects list

echo ""
read -p "使用するプロジェクトIDを入力してください: " PROJECT_ID

if [ ! -z "$PROJECT_ID" ]; then
    ~/google-cloud-sdk/bin/gcloud config set project $PROJECT_ID
    echo "✅ デフォルトプロジェクトを $PROJECT_ID に設定しました"

    # .envファイルの更新
    if [ -f ".env" ]; then
        sed -i.backup "s/GCP_PROJECT_ID=your-project-id/GCP_PROJECT_ID=$PROJECT_ID/" .env
        echo "📝 .envファイルのプロジェクトIDを更新しました"
    fi
fi

echo ""
echo "🧪 認証テスト:"
~/google-cloud-sdk/bin/gcloud auth list
echo ""
~/google-cloud-sdk/bin/gcloud config list

echo ""
echo "🚀 認証完了！これでVertex AIが使用できます。"