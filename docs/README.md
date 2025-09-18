# 月歌生成AI プロジェクト

## 🌙 概要

感想文から5-7-5形式の「月歌」を自動生成するAIシステムです。
月見光路会場の雰囲気に合った、誰でも理解できる平易な表現の俳句を生成します。

### 特徴
- 🎯 **5-7-5形式を厳守**（MeCabによる正確な音数カウント）
- 🤖 **RLHF（人間のフィードバックによる強化学習）**を採用
- ⚡ **10秒以内の高速応答**
- 🎨 **多様な表現**（同じ感想でも異なる月歌を生成）
- ☁️ **Cloud Run**でスケーラブルなAPI提供
- 🗄️ **Supabase**でユーザーデータ管理

## 🏗️ アーキテクチャ

```
[Webアプリ] → [Cloud Run (FastAPI)] → [月歌生成モデル]
     ↓                ↓
[Supabase DB] ← [認証・データ永続化]
```

### 技術スタック
- **API**: FastAPI
- **インフラ**: Google Cloud Run
- **データベース**: Supabase (PostgreSQL)
- **認証**: Supabase Auth
- **AI/ML**: Vertex AI, PyTorch, Transformers
- **日本語処理**: MeCab

## 📚 ドキュメント構成

| ドキュメント | 説明 | 対象フェーズ |
|------------|------|-------------|
| [01_setup.md](./01_setup.md) | 環境構築・初期設定 | 開始時 |
| [02_data_generation.md](./02_data_generation.md) | データ生成（Vertex AI） | Phase 1 |
| [03_evaluation_app.md](./03_evaluation_app.md) | 評価アプリケーション | Phase 2 |
| [04_model_training.md](./04_model_training.md) | モデル訓練（RLHF） | Phase 3 |
| [05_inference.md](./05_inference.md) | 推論・デプロイ | Phase 4 |
| [config_reference.md](./config_reference.md) | 設定ファイル詳細 | 全体 |
| [api_reference.md](./api_reference.md) | API仕様 | 開発時 |
| [troubleshooting.md](./troubleshooting.md) | トラブルシューティング | 必要時 |

## 🚀 クイックスタート

```bash
# 1. 環境構築
./setup_environment.sh

# 2. 仮想環境有効化
source venv/bin/activate

# 3. データ生成
python main.py generate-data --num-samples 1000

# 4. 評価アプリ起動
python main.py annotation-app

# 5. モデル訓練
python main.py train-rlhf

# 6. 月歌生成
python main.py generate "プロジェクションマッピングが綺麗だった"
```

## 📊 プロジェクト目標

### 学習データ
- **合計15,000件**のデータセット構築
- 初期学習用: 5,000件
- 人間評価用: 2,500件
- RLHF学習用: 7,500件

### 品質指標
- 5-7-5形式遵守率: > 95%
- 人間評価スコア: > 7.5/10
- 応答時間: < 10秒
- 多様性指数: > 0.8

## 🗂️ ディレクトリ構造

```
tsukiuta-rlhf-production/
├── docs/                # このドキュメント群
├── src/                 # ソースコード
├── annotation_app/      # 評価アプリ
├── data/               # データセット
├── models/             # 学習済みモデル
├── config.yaml         # 設定ファイル
└── main.py            # メインスクリプト
```

## 💡 開発フロー

```mermaid
graph LR
    A[環境構築] --> B[データ生成]
    B --> C[人間評価]
    C --> D[モデル訓練]
    D --> E[推論・デプロイ]
```

## 📝 入出力例

| 入力（感想） | 出力（月歌） |
|------------|------------|
| プロジェクションマッピングが綺麗だった | 幻想の 光あふれて 秋の月 |
| 体験コンテンツが楽しかった | 月明かり 楽しき体験 心躍る |
| 落ち着いた雰囲気がとても良かった | 静寂に 秋の月見る 心和む |

## 👥 必要リソース

- **開発者**: 2名
- **評価者**: 5名（データアノテーション）
- **GPU**: 1-2台（モデル訓練用）
- **Vertex AI**: データ生成用

## 📅 開発スケジュール

| Week | タスク | 詳細 |
|------|-------|------|
| Week 1 | 環境構築・データ生成 | [→ 01_setup.md](./01_setup.md), [02_data_generation.md](./02_data_generation.md) |
| Week 2 | 評価システム構築 | [→ 03_evaluation_app.md](./03_evaluation_app.md) |
| Week 3 | RLHF訓練 | [→ 04_model_training.md](./04_model_training.md) |
| Week 4 | デプロイ・最適化 | [→ 05_inference.md](./05_inference.md) |

## 🔗 関連リンク

- [MeCab公式](https://taku910.github.io/mecab/)
- [Hugging Face Transformers](https://huggingface.co/docs/transformers)
- [Vertex AI](https://cloud.google.com/vertex-ai)
- [Streamlit](https://streamlit.io/)

## 📧 お問い合わせ

プロジェクトに関する質問は、[troubleshooting.md](./troubleshooting.md)を参照するか、
プロジェクトチームまでご連絡ください。

---
**Version**: 1.0.0  
**Last Updated**: 2024  
**Status**: 🟢 Active Development