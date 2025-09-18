# 05. 推論・デプロイ

## 🎯 推論システム概要

### 要件
- **応答時間**: 10秒以内
- **同時リクエスト**: 100件以上
- **可用性**: 99%以上

### デプロイオプション
1. **ローカルAPI**: FastAPI
2. **クラウド**: Google Cloud Run
3. **エッジ**: ONNX変換

## 🚀 推論エンジン実装

### 基本推論クラス

```python
# src/tsukiuta_generator.py
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import MeCab
import re
from typing import List, Optional
import time

class TsukiutaGenerator:
    """月歌生成推論エンジン"""
    
    def __init__(
        self, 
        model_path: str = "models/rlhf/final",
        device: str = None
    ):
        # デバイス設定
        if device is None:
            self.device = torch.device(
                "cuda" if torch.cuda.is_available() else "cpu"
            )
        else:
            self.device = torch.device(device)
        
        # モデルとトークナイザー読み込み
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(model_path)
        self.model.to(self.device)
        self.model.eval()
        
        # MeCab初期化
        self.mecab = MeCab.Tagger()
        
        # キャッシュ（高速化）
        self.cache = {}
    
    def generate(
        self,
        impression: str,
        num_candidates: int = 5,
        temperature: float = 0.8,
        use_cache: bool = True
    ) -> str:
        """月歌生成"""
        
        start_time = time.time()
        
        # キャッシュチェック
        if use_cache and impression in self.cache:
            return self.cache[impression]
        
        # 入力フォーマット
        prompt = f"[INPUT]{impression}[OUTPUT]"
        
        # トークナイズ
        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=64
        ).to(self.device)
        
        candidates = []
        attempts = 0
        max_attempts = num_candidates * 2
        
        # 複数候補生成
        with torch.no_grad():
            while len(candidates) < num_candidates and attempts < max_attempts:
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=50,
                    temperature=temperature,
                    do_sample=True,
                    top_p=0.95,
                    top_k=50,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
                
                # デコード
                generated = self.tokenizer.decode(
                    outputs[0],
                    skip_special_tokens=False
                )
                
                # 月歌抽出
                tsukiuta = self.extract_tsukiuta(generated)
                
                if tsukiuta and self.validate_575(tsukiuta):
                    if tsukiuta not in [c[0] for c in candidates]:
                        score = self.score_tsukiuta(tsukiuta, impression)
                        candidates.append((tsukiuta, score))
                
                attempts += 1
                temperature = min(1.2, temperature + 0.05)
        
        # 最良の月歌選択
        if candidates:
            candidates.sort(key=lambda x: x[1], reverse=True)
            best_tsukiuta = candidates[0][0]
            
            # キャッシュ保存
            if use_cache:
                self.cache[impression] = best_tsukiuta
            
            # 処理時間チェック
            elapsed = time.time() - start_time
            if elapsed > 10:
                print(f"⚠️ 処理時間超過: {elapsed:.2f}秒")
            
            return best_tsukiuta
        
        return None
    
    def extract_tsukiuta(self, text: str) -> Optional[str]:
        """生成テキストから月歌抽出"""
        
        # パターン1: 特殊トークン形式
        pattern1 = r'\[KAMI5\]([^\[]+)\[NAKA7\]([^\[]+)\[SHIMO5\]([^\[]+)'
        match = re.search(pattern1, text)
        
        if match:
            kami = match.group(1).strip()
            naka = match.group(2).strip()
            shimo = match.group(3).strip()
            return f"{kami} {naka} {shimo}"
        
        # パターン2: OUTPUT後の文字列
        if "[OUTPUT]" in text:
            output_part = text.split("[OUTPUT]")[1]
            if "[SEP]" in output_part:
                output_part = output_part.split("[SEP]")[0]
            
            # スペース区切り
            parts = output_part.strip().split()
            if len(parts) >= 3:
                return " ".join(parts[:3])
        
        return None
    
    def validate_575(self, tsukiuta: str) -> bool:
        """5-7-5形式検証"""
        parts = tsukiuta.split()
        if len(parts) != 3:
            return False
        
        expected = [5, 7, 5]
        
        for i, part in enumerate(parts):
            count = self.count_mora(part)
            if count != expected[i]:
                return False
        
        return True
    
    def count_mora(self, text: str) -> int:
        """音数カウント"""
        node = self.mecab.parseToNode(text)
        mora_count = 0
        
        while node:
            features = node.feature.split(',')
            if len(features) > 7 and features[7] != '*':
                yomi = features[7]
                # 拗音処理
                yomi = re.sub(r'[ャュョァィゥェォ]', '', yomi)
                mora_count += len(yomi)
            node = node.next
        
        return mora_count
    
    def score_tsukiuta(self, tsukiuta: str, impression: str) -> float:
        """月歌スコアリング"""
        score = 0.0
        
        # 会場キーワード
        venue_keywords = ['月', '光', '秋', '夜', '明かり']
        for keyword in venue_keywords:
            if keyword in tsukiuta:
                score += 1.0
        
        # 感想との関連性
        imp_words = self.extract_keywords(impression)
        for word in imp_words:
            if word in tsukiuta:
                score += 2.0
        
        # 自然さ（簡易評価）
        if self.check_naturalness(tsukiuta):
            score += 1.0
        
        return score
    
    def extract_keywords(self, text: str) -> List[str]:
        """キーワード抽出"""
        keywords = []
        node = self.mecab.parseToNode(text)
        
        while node:
            features = node.feature.split(',')
            # 名詞、動詞、形容詞を抽出
            if features[0] in ['名詞', '動詞', '形容詞']:
                if len(node.surface) > 1:  # 1文字は除外
                    keywords.append(node.surface)
            node = node.next
        
        return keywords
    
    def check_naturalness(self, tsukiuta: str) -> bool:
        """自然さチェック（簡易版）"""
        # ひらがな・漢字のバランス
        hiragana = len(re.findall(r'[ぁ-ん]', tsukiuta))
        kanji = len(re.findall(r'[一-龥]', tsukiuta))
        total = len(tsukiuta.replace(' ', ''))
        
        if total == 0:
            return False
        
        hiragana_ratio = hiragana / total
        
        # 適切なバランス（30-70%）
        return 0.3 <= hiragana_ratio <= 0.7
```

## 🌐 FastAPI サーバー（Cloud Run対応）

### API実装

```python
# src/api_server.py
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
import os

# Supabase連携
from supabase import create_client, Client
from app.core.security import get_current_user

# リクエスト/レスポンスモデル
class GenerateRequest(BaseModel):
    impression: str
    num_candidates: Optional[int] = 5
    temperature: Optional[float] = 0.8

class GenerateResponse(BaseModel):
    tsukiuta: str
    processing_time: float
    timestamp: str
    generation_id: Optional[str] = None  # Supabase ID

class BatchGenerateRequest(BaseModel):
    impressions: List[str]
    num_candidates: Optional[int] = 3

class BatchGenerateResponse(BaseModel):
    results: List[GenerateResponse]
    total_time: float

# グローバル変数
generator = None
supabase_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """アプリケーションライフサイクル管理"""
    global generator, supabase_client
    
    # 起動時: モデルとDB接続初期化
    generator = TsukiutaGenerator("models/rlhf/final")
    supabase_client = create_client(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_SERVICE_KEY"]
    )
    yield
    # シャットダウン時のクリーンアップ

# FastAPIアプリ（Cloud Run対応）
app = FastAPI(
    title="月歌生成API",
    description="感想から5-7-5の月歌を生成",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan
)

# ミドルウェア設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ジェネレーター初期化
from tsukiuta_generator import TsukiutaGenerator
generator = TsukiutaGenerator("models/rlhf/final")

# スレッドプール（並列処理用）
executor = ThreadPoolExecutor(max_workers=4)

@app.get("/health")
async def health_check():
    """Cloud Runヘルスチェック用エンドポイント"""
    return {
        "status": "healthy",
        "service": "tsukiuta-generator",
        "revision": os.environ.get("K_REVISION", "local")
    }

@app.post("/generate", response_model=GenerateResponse)
async def generate(
    request: GenerateRequest,
    current_user: dict = Depends(get_current_user)  # 認証必須
):
    """単一生成（認証付き）"""
    
    start_time = datetime.now()
    
    try:
        # 非同期実行
        loop = asyncio.get_event_loop()
        tsukiuta = await loop.run_in_executor(
            executor,
            generator.generate,
            request.impression,
            request.num_candidates,
            request.temperature
        )
        
        if not tsukiuta:
            raise HTTPException(
                status_code=500,
                detail="生成に失敗しました"
            )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Supabaseに保存
        result = supabase_client.table('generations').insert({
            'user_id': current_user['sub'],
            'impression': request.impression,
            'tsukiuta': tsukiuta,
            'processing_time': processing_time
        }).execute()
        
        return GenerateResponse(
            tsukiuta=tsukiuta,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat(),
            generation_id=result.data[0]['id'] if result.data else None
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate/batch", response_model=BatchGenerateResponse)
async def generate_batch(request: BatchGenerateRequest):
    """バッチ生成"""
    
    start_time = datetime.now()
    results = []
    
    # 並列処理
    tasks = []
    for impression in request.impressions:
        task = generate(GenerateRequest(
            impression=impression,
            num_candidates=request.num_candidates
        ))
        tasks.append(task)
    
    # 結果収集
    responses = await asyncio.gather(*tasks, return_exceptions=True)
    
    for response in responses:
        if not isinstance(response, Exception):
            results.append(response)
    
    total_time = (datetime.now() - start_time).total_seconds()
    
    return BatchGenerateResponse(
        results=results,
        total_time=total_time
    )

@app.get("/validate/{tsukiuta}")
async def validate(tsukiuta: str):
    """5-7-5検証"""
    
    is_valid = generator.validate_575(tsukiuta)
    parts = tsukiuta.split()
    
    counts = []
    if len(parts) == 3:
        counts = [generator.count_mora(p) for p in parts]
    
    return {
        "tsukiuta": tsukiuta,
        "is_valid": is_valid,
        "parts": parts,
        "mora_counts": counts
    }

@app.get("/stats")
async def stats():
    """統計情報"""
    
    return {
        "cache_size": len(generator.cache),
        "device": str(generator.device),
        "model_path": "models/rlhf/final"
    }

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
```

### 起動スクリプト

```bash
# scripts/start_api.sh
#!/bin/bash

echo "🌐 月歌生成API起動中..."

# 環境変数
export MODEL_PATH="models/rlhf/final"
export CUDA_VISIBLE_DEVICES=0

# サーバー起動
uvicorn src.api_server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 1 \
    --log-level info \
    --reload

echo "✅ API起動完了: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
```

## 🐳 Cloud Run デプロイ

### 最適化されたDockerfile

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app

# システムパッケージ（Cloud Run用に最適化）
RUN apt-get update && apt-get install -y \
    gcc g++ \
    mecab libmecab-dev mecab-ipadic-utf8 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Pythonパッケージ
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -m unidic download

# アプリケーションコピー
COPY src/ ./src/
COPY models/ ./models/
COPY config.yaml .

# Cloud Runはポート8080を使用
ENV PORT=8080
EXPOSE 8080

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Cloud Run用起動コマンド
CMD exec uvicorn src.api_server:app --host 0.0.0.0 --port ${PORT}
```

### Cloud Build設定（cloudbuild.yaml）

```yaml
steps:
  # Docker イメージビルド
  - name: 'gcr.io/cloud-builders/docker'
    args:
      - 'build'
      - '-t'
      - 'gcr.io/$PROJECT_ID/tsukiuta-api:$COMMIT_SHA'
      - '-t'
      - 'gcr.io/$PROJECT_ID/tsukiuta-api:latest'
      - '.'

  # Container Registryにプッシュ
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/tsukiuta-api:$COMMIT_SHA']

  # Cloud Runデプロイ
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'tsukiuta-api'
      - '--image=gcr.io/$PROJECT_ID/tsukiuta-api:$COMMIT_SHA'
      - '--region=asia-northeast1'
      - '--platform=managed'
      - '--memory=2Gi'
      - '--cpu=2'
      - '--timeout=60'
      - '--concurrency=100'
      - '--min-instances=1'
      - '--max-instances=10'
      - '--set-secrets=SUPABASE_URL=supabase-url:latest,SUPABASE_SERVICE_KEY=supabase-service-key:latest'

images:
  - 'gcr.io/$PROJECT_ID/tsukiuta-api:$COMMIT_SHA'
  - 'gcr.io/$PROJECT_ID/tsukiuta-api:latest'

## ⚡ パフォーマンス最適化

### ONNX変換

```python
# src/export_onnx.py
from optimum.onnxruntime import ORTModelForCausalLM
import torch

def export_to_onnx(
    model_path: str = "models/rlhf/final",
    output_path: str = "models/onnx"
):
    """ONNX形式にエクスポート"""
    
    print("🔄 ONNX変換中...")
    
    model = ORTModelForCausalLM.from_pretrained(
        model_path,
        export=True
    )
    
    model.save_pretrained(output_path)
    
    print(f"✅ ONNX保存完了: {output_path}")
```

### バッチ推論最適化

```python
# src/batch_optimizer.py
import torch
from typing import List

class BatchOptimizer:
    """バッチ推論最適化"""
    
    def __init__(self, generator, max_batch_size: int = 32):
        self.generator = generator
        self.max_batch_size = max_batch_size
    
    @torch.no_grad()
    def batch_generate(self, impressions: List[str]) -> List[str]:
        """効率的なバッチ生成"""
        
        results = []
        
        # バッチ分割
        for i in range(0, len(impressions), self.max_batch_size):
            batch = impressions[i:i + self.max_batch_size]
            
            # パディング付きトークナイズ
            prompts = [f"[INPUT]{imp}[OUTPUT]" for imp in batch]
            
            inputs = self.generator.tokenizer(
                prompts,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=64
            ).to(self.generator.device)
            
            # バッチ生成
            outputs = self.generator.model.generate(
                **inputs,
                max_new_tokens=50,
                temperature=0.8,
                do_sample=True,
                num_return_sequences=1
            )
            
            # デコード
            for output in outputs:
                text = self.generator.tokenizer.decode(
                    output,
                    skip_special_tokens=False
                )
                tsukiuta = self.generator.extract_tsukiuta(text)
                results.append(tsukiuta)
        
        return results
```

## 📱 Web UI

### Streamlit UI

```python
# src/web_ui.py
import streamlit as st
import requests
import json

st.set_page_config(
    page_title="月歌生成",
    page_icon="🌙",
    layout="centered"
)

st.title("🌙 月歌生成システム")
st.write("感想を入力すると、5-7-5形式の月歌を生成します")

# API URL
API_URL = "http://localhost:8000"

# 入力
impression = st.text_area(
    "感想を入力してください",
    placeholder="例: プロジェクションマッピングが綺麗だった",
    height=100
)

# 設定
col1, col2 = st.columns(2)
with col1:
    num_candidates = st.slider("候補数", 1, 10, 5)
with col2:
    temperature = st.slider("創造性", 0.5, 1.2, 0.8)

# 生成ボタン
if st.button("月歌を生成", type="primary"):
    if impression:
        with st.spinner("生成中..."):
            # API呼び出し
            response = requests.post(
                f"{API_URL}/generate",
                json={
                    "impression": impression,
                    "num_candidates": num_candidates,
                    "temperature": temperature
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # 結果表示
                st.success("生成完了！")
                st.markdown("### 生成された月歌")
                st.markdown(f"## {data['tsukiuta']}")
                
                # 5-7-5分解
                parts = data['tsukiuta'].split()
                if len(parts) == 3:
                    st.caption(f"上の句: {parts[0]}")
                    st.caption(f"中の句: {parts[1]}")
                    st.caption(f"下の句: {parts[2]}")
                
                # 処理時間
                st.info(f"処理時間: {data['processing_time']:.2f}秒")
            else:
                st.error("生成に失敗しました")
    else:
        st.warning("感想を入力してください")
```

## 📌 次のステップ

推論システムが完成したら:

1. **設定詳細** → [config_reference.md](./config_reference.md)
2. **API仕様** → [api_reference.md](./api_reference.md)  
3. **トラブル対応** → [troubleshooting.md](./troubleshooting.md)

---
[← モデル訓練](./04_model_training.md) | [次へ: 設定ファイル →](./config_reference.md)