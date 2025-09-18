# トラブルシューティング

## 🔍 よくある問題と解決方法

### 環境構築関連

#### 問題: Python バージョンエラー
```
Error: Python 3.9+ is required
```

**解決方法:**
```bash
# Pythonバージョン確認
python --version

# pyenvでPython 3.9インストール
pyenv install 3.9.16
pyenv local 3.9.16

# または condaで環境作成
conda create -n tsukiuta python=3.9
conda activate tsukiuta
```

#### 問題: pip パッケージインストールエラー
```
ERROR: Could not find a version that satisfies the requirement
```

**解決方法:**
```bash
# pipアップグレード
python -m pip install --upgrade pip

# キャッシュクリア
pip cache purge

# インデックスURL指定
pip install -r requirements.txt --index-url https://pypi.org/simple/

# 個別インストール（問題のあるパッケージを特定）
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install transformers
```

### MeCab関連

#### 問題: MeCabインストールエラー
```
error: Microsoft Visual C++ 14.0 or greater is required
```

**解決方法（Windows）:**
1. Visual Studio Build Tools インストール
   - https://visualstudio.microsoft.com/visual-cpp-build-tools/
2. 代替パッケージ使用
```bash
pip install mecab-python3-windows
```

**解決方法（macOS）:**
```bash
brew install mecab
brew install mecab-ipadic
pip install mecab-python3
```

**解決方法（Ubuntu/Debian）:**
```bash
sudo apt-get update
sudo apt-get install mecab libmecab-dev mecab-ipadic-utf8
pip install mecab-python3
```

#### 問題: MeCab辞書エラー
```
RuntimeError: Failed to initialize MeCab
```

**解決方法:**
```bash
# unidic辞書インストール
python -m unidic download

# 環境変数設定（必要な場合）
export MECAB_PATH=/usr/local/lib/mecab/dic/mecab-ipadic-neologd
```

### Google Cloud / Vertex AI関連

#### 問題: 認証エラー
```
google.auth.exceptions.DefaultCredentialsError
```

**解決方法:**
```bash
# 方法1: gcloud認証
gcloud auth login
gcloud auth application-default login

# 方法2: サービスアカウントキー
export GOOGLE_APPLICATION_CREDENTIALS="path/to/credentials.json"

# 方法3: .envファイルに設定
echo "GOOGLE_APPLICATION_CREDENTIALS=./credentials.json" >> .env
```

#### 問題: Vertex AI APIが有効でない
```
Error: Vertex AI API has not been used in project
```

**解決方法:**
```bash
# APIを有効化
gcloud services enable aiplatform.googleapis.com

# プロジェクト設定確認
gcloud config get-value project

# プロジェクト設定
gcloud config set project YOUR_PROJECT_ID
```

#### 問題: Quotaエラー
```
Quota exceeded for aiplatform.googleapis.com
```

**解決方法:**
1. レート制限を確認
2. リトライロジックを実装
```python
import time
from typing import Callable

def retry_with_backoff(func: Callable, max_retries: int = 3):
    for i in range(max_retries):
        try:
            return func()
        except Exception as e:
            if i == max_retries - 1:
                raise
            time.sleep(2 ** i)  # 指数バックオフ
```

### モデル訓練関連

#### 問題: CUDA out of memory
```
RuntimeError: CUDA out of memory
```

**解決方法:**
```python
# 1. バッチサイズを減らす
config.yaml:
  training:
    batch_size: 4  # 8から減らす

# 2. gradient_accumulation_stepsを増やす
  gradient_accumulation_steps: 4  # 2から増やす

# 3. モデルを小さくする
  model:
    base_model: "rinna/japanese-gpt2-small"  # mediumから変更

# 4. メモリクリア
import torch
torch.cuda.empty_cache()

# 5. 混合精度訓練
  fp16: true
```

#### 問題: 訓練が収束しない
```
Loss not decreasing
```

**解決方法:**
```python
# 1. 学習率調整
learning_rate: 1e-5  # 5e-5から下げる

# 2. ウォームアップ追加
warmup_steps: 1000

# 3. データ品質確認
python scripts/check_data_quality.py

# 4. 正則化追加
weight_decay: 0.01
```

### 推論関連

#### 問題: 生成が遅い（10秒以上）
```
Processing time exceeded: 12.34s
```

**解決方法:**
```python
# 1. キャッシュ有効化
generator = TsukiutaGenerator(use_cache=True)

# 2. バッチ処理
batch_generator = BatchOptimizer(generator)

# 3. GPUを使用
device = "cuda" if torch.cuda.is_available() else "cpu"

# 4. モデル量子化
model = torch.quantization.quantize_dynamic(
    model, {torch.nn.Linear}, dtype=torch.qint8
)

# 5. ONNX変換
python src/export_onnx.py
```

#### 問題: 5-7-5形式が正しくない
```
Generated tsukiuta does not match 5-7-5 format
```

**解決方法:**
```python
# 1. 音数カウント確認
def debug_mora_count(text: str):
    mecab = MeCab.Tagger()
    node = mecab.parseToNode(text)
    while node:
        print(f"{node.surface}: {node.feature}")
        node = node.next

# 2. 特殊文字の処理
text = text.strip()
text = re.sub(r'[「」『』（）｛｝]', '', text)

# 3. 拗音の処理
yomi = re.sub(r'[ャュョァィゥェォ]', '', yomi)

# 4. 生成候補数を増やす
num_candidates = 10  # 5から増やす
```

### API関連

#### 問題: FastAPIサーバーが起動しない
```
ImportError: No module named 'uvicorn'
```

**解決方法:**
```bash
# uvicornインストール
pip install uvicorn[standard]

# 起動確認
python -c "import uvicorn; print(uvicorn.__version__)"

# 別の起動方法
python -m uvicorn src.api_server:app --reload
```

#### 問題: CORSエラー
```
Access to fetch at 'http://localhost:8000' from origin 'http://localhost:3000' has been blocked by CORS policy
```

**解決方法:**
```python
# api_server.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # フロントエンドURL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 評価アプリ関連

#### 問題: Streamlitアプリが表示されない
```
Error: Streamlit requires Python 3.7+
```

**解決方法:**
```bash
# Streamlit再インストール
pip uninstall streamlit
pip install streamlit

# ポート確認
lsof -i :8501  # macOS/Linux
netstat -ano | findstr :8501  # Windows

# 別ポートで起動
streamlit run annotation_app/app.py --server.port 8502
```

#### 問題: データベース接続エラー
```
sqlite3.OperationalError: unable to open database file
```

**解決方法:**
```bash
# ディレクトリ作成
mkdir -p data/annotated

# 権限設定
chmod 755 data/annotated

# データベース初期化
python -c "from annotation_app.app import TsukiutaEvaluationApp; app = TsukiutaEvaluationApp(); app.init_database()"
```

## 🛠️ デバッグツール

### ログレベル設定

```python
# src/utils/logger.py
import logging

def setup_logger(level: str = "DEBUG"):
    logging.basicConfig(
        level=getattr(logging, level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('debug.log')
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logger("DEBUG")
```

### メモリプロファイリング

```python
# scripts/profile_memory.py
import tracemalloc
import psutil

def profile_memory():
    tracemalloc.start()
    
    # 処理実行
    generator = TsukiutaGenerator()
    result = generator.generate("テスト")
    
    current, peak = tracemalloc.get_traced_memory()
    print(f"Current memory: {current / 10**6:.1f} MB")
    print(f"Peak memory: {peak / 10**6:.1f} MB")
    
    # システム全体
    process = psutil.Process()
    print(f"RSS: {process.memory_info().rss / 10**6:.1f} MB")
```

### 処理時間計測

```python
# src/utils/timer.py
import time
from contextlib import contextmanager

@contextmanager
def timer(name: str = "Process"):
    start = time.time()
    try:
        yield
    finally:
        elapsed = time.time() - start
        print(f"{name} took {elapsed:.2f} seconds")

# 使用例
with timer("Generation"):
    result = generator.generate("感想")
```

## 📞 サポート

### コミュニティ
- GitHub Issues: プロジェクトのIssuesページ
- Discord: コミュニティチャンネル
- Slack: 開発者チャンネル

### ログ収集

問題報告時は以下の情報を含めてください：

```bash
# システム情報
python -c "import sys; print(sys.version)"
pip list | grep -E "(torch|transformers|mecab)"

# エラーログ
tail -n 100 logs/error.log

# 環境変数（機密情報は除く）
env | grep -E "(GOOGLE|GCP|CUDA)"
```

### よくある質問（FAQ）

**Q: 月歌が生成されない**
A: 以下を確認してください：
1. モデルファイルが存在するか
2. 入力が100文字以内か
3. GPUメモリが十分か

**Q: 訓練が遅い**
A: GPUを使用しているか確認：
```python
import torch
print(torch.cuda.is_available())
```

**Q: APIレスポンスが返ってこない**
A: タイムアウト設定を調整：
```python
response = requests.post(url, timeout=30)
```

## 🔄 アップデート情報

最新の情報は以下を参照：
- [GitHub Releases](https://github.com/your-org/tsukiuta-generator/releases)
- [Change Log](./CHANGELOG.md)

---
[← API仕様](./api_reference.md) | [トップへ →](./README.md)