# 01. 環境構築・初期設定

## 📋 前提条件

### システム要件
- **OS**: macOS 11+ / Linux / Windows
- **Python**: 3.9以上
- **メモリ**: 8GB以上（推奨16GB）
- **ストレージ**: 10GB以上の空き容量
- **GPU**: オプション（モデル訓練高速化用）

### 必要なアカウント
- **Google Cloud Platform** (Vertex AI用)
- **Supabase** (データベース・認証用、オプション)
- **GitHub** (バージョン管理用)

## 🚀 セットアップ手順

### 1. 自動セットアップ（推奨）

```bash
# セットアップスクリプトを実行
chmod +x setup_environment.sh
./setup_environment.sh

# または make コマンドで
make setup
```

### 2. 手動セットアップ

プロジェクトのクローン/作成:

```bash
# 新規作成の場合
mkdir ~/projects/tsukiuta
cd ~/projects/tsukiuta

# GitHubからクローンの場合
git clone <repository-url> tsukiuta
cd tsukiuta
```

### 3. 仮想環境の作成

#### **macOS/Linux**
```bash
# 仮想環境作成
python3 -m venv venv

# 有効化
source venv/bin/activate

# 確認
which python
# → project_path/venv/bin/python
```

#### **Windows**
```batch
# 仮想環境作成
python -m venv venv

# 有効化（Command Prompt）
venv\Scripts\activate.bat

# 有効化（PowerShell）
venv\Scripts\Activate.ps1

# 確認
where python
```

### 4. 基本パッケージのインストール

```bash
# pipのアップグレード
python -m pip install --upgrade pip

# 基本パッケージ
pip install -r requirements.txt

# MeCab辞書のダウンロード
python -m unidic download
```

### 5. MeCabのセットアップ

#### **Ubuntu/Debian**
```bash
sudo apt-get update
sudo apt-get install mecab libmecab-dev mecab-ipadic-utf8
```

#### **macOS**
```bash
brew install mecab mecab-ipadic
```

#### **Windows**
```batch
# 事前にVisual C++ Build Toolsが必要
# https://visualstudio.microsoft.com/visual-cpp-build-tools/
# MeCab本体のインストールは以下を参照:
# https://github.com/SamuraiT/mecab-python3#windows
```

**動作確認**:
```python
import MeCab
mecab = MeCab.Tagger()
print(mecab.parse("これはテストです"))
# 正常に形態素解析結果が表示されればOK
```

### 6. Google Cloud設定

```bash
# 1. gcloud CLIのインストール
# https://cloud.google.com/sdk/docs/install

# 2. 認証
gcloud auth login
gcloud auth application-default login

# 3. プロジェクト設定
gcloud config set project YOUR_PROJECT_ID

# 4. Vertex AI APIの有効化
gcloud services enable aiplatform.googleapis.com

# 5. 動作確認
gcloud auth list
gcloud config get-value project
```

### 7. 環境変数の設定

`.env`ファイルを作成:

```bash
# .env.exampleをコピー
cp .env.example .env

# 必要な項目を編集
nano .env
```

**最低限の設定項目**:
```bash
# Google Cloud (必須)
GCP_PROJECT_ID=your-project-id
GCP_REGION=asia-northeast1

# モデル設定
BASE_MODEL=rinna/japanese-gpt2-medium

# アプリケーション
DEBUG=true
LOG_LEVEL=INFO
```

### 8. データベースセットアップ（オプション）

#### SQLite（開発用・デフォルト）
```bash
# 自動的にSQLiteファイルが作成されます
# 特別な設定は不要
```

#### Supabase（本番用）
```bash
# 1. Supabaseプロジェクト作成
# https://app.supabase.com でプロジェクト作成

# 2. .envファイルに設定追加
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
```

### 9. 動作確認

```bash
# 環境チェック実行
python check_environment.py

# またはmakeコマンドで
make status
```

**期待される出力**:
```
✅ Python 3.9+ found
✅ MeCab working
✅ Google Cloud credentials set
✅ Virtual environment active
✅ All dependencies installed
```

## 🔍 環境確認スクリプト

`check_environment.py`（プロジェクトルートに自動作成されます）:

```python
#!/usr/bin/env python3
"""環境構築確認スクリプト"""
import sys
import os
import importlib

def check_all():
    """全項目チェック実行"""
    checks = [
        ('Python Version', check_python),
        ('Core Packages', check_packages),
        ('MeCab', check_mecab),
        ('Environment', check_environment),
        ('Project Structure', check_structure)
    ]

    print("🌙 Tsukiuta 環境チェック")
    print("=" * 40)

    all_passed = True
    for name, func in checks:
        print(f"\n[{name}]")
        result = func()
        if not result:
            all_passed = False

    print("\n" + "=" * 40)
    if all_passed:
        print("🎉 すべてのチェックに合格しました！")
        print("次のステップ: python main.py generate-data --num-samples 10")
    else:
        print("❌ いくつかの項目で問題があります")
        print("setup_environment.shを再実行してください")

def check_python():
    """Pythonバージョンチェック"""
    v = sys.version_info
    if v.major >= 3 and v.minor >= 9:
        print(f"✅ Python {v.major}.{v.minor}.{v.micro}")
        return True
    else:
        print(f"❌ Python 3.9+ required (current: {v.major}.{v.minor})")
        return False

def check_packages():
    """重要パッケージのチェック"""
    essential_packages = [
        'torch', 'transformers', 'MeCab',
        'streamlit', 'pandas', 'google.cloud.aiplatform'
    ]

    all_ok = True
    for pkg in essential_packages:
        try:
            m = importlib.import_module(pkg)
            version = getattr(m, '__version__', 'installed')
            print(f"✅ {pkg}: {version}")
        except ImportError:
            print(f"❌ {pkg}: Not installed")
            all_ok = False
    return all_ok

def check_mecab():
    """MeCab動作チェック"""
    try:
        import MeCab
        mecab = MeCab.Tagger()
        result = mecab.parse("月歌生成テスト")
        if "月" in result and "歌" in result:
            print("✅ MeCab: Working properly")
            return True
        else:
            print("⚠️ MeCab: Parse result unusual")
            return False
    except Exception as e:
        print(f"❌ MeCab: {str(e)}")
        return False

def check_environment():
    """環境変数・設定ファイルチェック"""
    all_ok = True

    if os.path.exists('.env'):
        print("✅ .env file exists")
    else:
        print("⚠️ .env file not found (using defaults)")

    if os.environ.get('GCP_PROJECT_ID'):
        print("✅ GCP_PROJECT_ID set")
    else:
        print("⚠️ GCP_PROJECT_ID not set")
        all_ok = False

    return all_ok

def check_structure():
    """プロジェクト構造チェック"""
    required_dirs = [
        'src', 'data/raw', 'data/processed', 'data/annotated',
        'models', 'annotation_app', 'logs'
    ]

    all_ok = True
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"✅ {dir_path}/")
        else:
            print(f"❌ {dir_path}/ missing")
            all_ok = False

    return all_ok

if __name__ == "__main__":
    check_all()
```

## 🐍 Conda環境（MeCabトラブル時）

MeCabのインストールが困難な場合:

```bash
# Miniconda インストール後
conda create -n tsukiuta python=3.9
conda activate tsukiuta

# Condaでインストール
conda install -c conda-forge mecab python-mecab
conda install pytorch torchvision -c pytorch
conda install pandas numpy

# pipで残りをインストール
pip install -r requirements.txt
```

## 🔧 開発環境設定

### VSCode（推奨）

`.vscode/settings.json`:
```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
    "python.terminal.activateEnvironment": true,
    "editor.formatOnSave": true,
    "files.exclude": {
        "**/__pycache__": true,
        "venv/": true,
        "*.pyc": true
    }
}
```

### PyCharm
1. File → Settings → Project → Python Interpreter
2. Add Interpreter → Existing environment
3. `./venv/bin/python` を選択

## ⚡ クイックスタートコマンド

### 1分セットアップ
```bash
# 全自動セットアップ
make setup

# または直接実行
./setup_environment.sh
```

### 開発開始
```bash
# 仮想環境有効化
source venv/bin/activate

# テストデータ生成（10件）
python main.py generate-data --num-samples 10

# 評価アプリ起動
python main.py annotation-app
```

## 📋 利用可能なコマンド一覧

```bash
# 基本コマンド
make help           # 全コマンド表示
make setup          # 初期環境構築
make run           # 開発サーバー起動
make test          # テスト実行

# データ関連
make generate-data  # サンプルデータ生成
make annotation    # 評価アプリ起動

# 開発用
make format        # コード整形
make lint          # コード品質チェック
make clean         # 一時ファイル削除
```

## 🎯 プロジェクト目標の再確認

この環境で以下を実現します:

1. **5-7-5形式の厳密な遵守** (MeCabによる音数カウント)
2. **感想文から月歌への自動変換**
3. **人間評価によるRLHF学習**
4. **10秒以内の高速応答**
5. **Streamlitによる評価インターフェース**

## 📌 次のステップ

環境構築が完了したら:

1. **データ生成開始** → [02_data_generation.md](./02_data_generation.md)
2. **設定の詳細確認** → [config_reference.md](./config_reference.md)
3. **問題が発生したら** → [troubleshooting.md](./troubleshooting.md)

---
[← README](../README.md) | [次へ: データ生成 →](./02_data_generation.md)