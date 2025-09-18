# 02. データ生成（Vertex AI）

## 📊 データ生成目標

### 目標数値
- **合計**: 15,000件
- **初期学習用**: 5,000件（基本3,000 + 多様性2,000）
- **人間評価用**: 2,500件（個別1,500 + ペア1,000）
- **RLHF用**: 7,500件（評価済み2,500 + 追加5,000）

## 🎯 Vertex AI セットアップ

### 1. Vertex AI 初期設定

```python
# src/utils/vertex_client.py
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
import os
from typing import List, Dict

class VertexAIClient:
    def __init__(self):
        # プロジェクト初期化
        vertexai.init(
            project=os.environ['GCP_PROJECT_ID'],
            location=os.environ['GCP_REGION']
        )
        
        # Gemini モデル設定
        self.model = GenerativeModel("gemini-1.5-flash")
        
        # 生成設定（表現の自由度を高める）
        self.config = GenerationConfig(
            temperature=0.9,
            max_output_tokens=1024,
            top_p=0.95,
            top_k=40
        )
    
    def generate(self, prompt: str) -> str:
        response = self.model.generate_content(
            prompt,
            generation_config=self.config
        )
        return response.text
```

### 2. 環境設定確認

```bash
# Vertex AI API有効化
gcloud services enable aiplatform.googleapis.com

# 認証確認
gcloud auth list

# プロジェクト確認
gcloud config get-value project
```

## 🔄 データ生成スクリプト

### メイン生成クラス

```python
# src/dataset_generator.py
import json
import random
from typing import List, Dict, Tuple
from tqdm import tqdm
import pandas as pd

class TsukiutaDatasetGenerator:
    def __init__(self, vertex_client):
        self.client = vertex_client
        self.styles = [
            "伝統的", "現代的", "ユーモラス", 
            "感動的", "独創的", "シンプル"
        ]
        self.themes = [
            "プロジェクションマッピング", "光の演出",
            "体験コンテンツ", "会場の雰囲気", 
            "月明かり", "秋の夜"
        ]
    
    def generate_batch(
        self, 
        num_samples: int = 10,
        style: str = None,
        theme: str = None
    ) -> List[Dict]:
        """バッチ生成"""
        
        if not style:
            style = random.choice(self.styles)
        if not theme:
            theme = random.choice(self.themes)
        
        prompt = self._create_prompt(style, theme, num_samples)
        response = self.client.generate(prompt)
        
        return self._parse_response(response)
    
    def _create_prompt(
        self, 
        style: str, 
        theme: str, 
        num: int
    ) -> str:
        return f'''
月見光路イベントの感想から{style}な5-7-5の月歌を生成してください。

テーマ: {theme}
生成数: {num}個

条件:
1. 必ず5-7-5の音数（ひらがなで数える）
2. 感想は20-50文字程度
3. 月歌は感想を反映
4. 会場の雰囲気（月、光、秋）を含む
5. 多様な表現を心がける

JSON形式で出力:
[
  {{
    "impression": "感想文",
    "tsukiuta": "五文字 七文字の句 五文字",
    "style": "{style}",
    "theme": "{theme}"
  }}
]
'''
    
    def _parse_response(self, response: str) -> List[Dict]:
        try:
            # JSON部分を抽出
            start = response.find('[')
            end = response.rfind(']') + 1
            json_str = response[start:end]
            return json.loads(json_str)
        except:
            return []
```

### 大規模データ生成

```python
# src/generate_dataset.py
import os
from datetime import datetime
from pathlib import Path

def generate_large_dataset(
    target_count: int = 5000,
    batch_size: int = 50
) -> pd.DataFrame:
    """大規模データセット生成"""
    
    # クライアント初期化
    from utils.vertex_client import VertexAIClient
    client = VertexAIClient()
    generator = TsukiutaDatasetGenerator(client)
    
    all_data = []
    styles = generator.styles
    themes = generator.themes
    
    # プログレスバー付きで生成
    total_batches = target_count // batch_size
    
    with tqdm(total=target_count) as pbar:
        for i in range(total_batches):
            # スタイルとテーマをローテーション
            style = styles[i % len(styles)]
            theme = themes[i % len(themes)]
            
            # バッチ生成
            batch = generator.generate_batch(
                num_samples=batch_size,
                style=style,
                theme=theme
            )
            
            # データ追加
            all_data.extend(batch)
            pbar.update(len(batch))
            
            # API制限対策（1秒待機）
            time.sleep(1)
    
    # DataFrameに変換
    df = pd.DataFrame(all_data)
    
    # 品質チェック
    df = quality_check(df)
    
    return df

def quality_check(df: pd.DataFrame) -> pd.DataFrame:
    """品質チェック"""
    from utils.mecab_utils import count_mora
    
    valid_rows = []
    
    for _, row in df.iterrows():
        tsukiuta = row['tsukiuta']
        parts = tsukiuta.split()
        
        if len(parts) == 3:
            # 5-7-5チェック
            counts = [count_mora(p) for p in parts]
            if counts == [5, 7, 5]:
                valid_rows.append(row)
    
    return pd.DataFrame(valid_rows)
```

## 📝 実行コマンド

### 基本的な実行

```bash
# 1000件のデータ生成
python main.py generate-data --num-samples 1000

# スタイル指定
python main.py generate-data --style "現代的" --num-samples 500

# バッチサイズ指定
python main.py generate-data --num-samples 5000 --batch-size 100
```

### Python スクリプトで実行

```python
# scripts/generate_initial_data.py
#!/usr/bin/env python3

import sys
sys.path.append('..')

from src.generate_dataset import generate_large_dataset
import pandas as pd

def main():
    print("📊 初期データセット生成開始...")
    
    # Phase 1: 基本データ（3000件）
    print("\n[Phase 1] 基本データ生成中...")
    basic_df = generate_large_dataset(
        target_count=3000,
        batch_size=50
    )
    basic_df.to_csv('data/raw/basic_dataset.csv', index=False)
    print(f"✅ 基本データ: {len(basic_df)}件")
    
    # Phase 2: 多様性データ（2000件）
    print("\n[Phase 2] 多様性データ生成中...")
    diverse_df = generate_large_dataset(
        target_count=2000,
        batch_size=50
    )
    diverse_df.to_csv('data/raw/diverse_dataset.csv', index=False)
    print(f"✅ 多様性データ: {len(diverse_df)}件")
    
    # 統合
    full_df = pd.concat([basic_df, diverse_df], ignore_index=True)
    full_df.to_csv('data/raw/full_dataset.csv', index=False)
    
    print(f"\n✨ 生成完了！合計: {len(full_df)}件")
    
    # 統計表示
    print("\n📈 統計情報:")
    print(f"- スタイル分布:\n{full_df['style'].value_counts()}")
    print(f"- テーマ分布:\n{full_df['theme'].value_counts()}")

if __name__ == "__main__":
    main()
```

## 🎨 多様性確保の工夫

### プロンプトバリエーション

```python
# src/prompt_templates.py

STYLE_PROMPTS = {
    "伝統的": "古典的な表現と季語を使った",
    "現代的": "現代的な言葉遣いとデジタル要素を含む",
    "ユーモラス": "ユーモアと遊び心のある",
    "感動的": "心に響く感動的な",
    "独創的": "型破りで創造的な",
    "シンプル": "シンプルで分かりやすい"
}

EMOTION_TEMPLATES = {
    "positive": ["感動した", "楽しかった", "美しかった", "素晴らしかった"],
    "neutral": ["興味深かった", "印象的だった", "発見があった"],
    "negative": ["混雑していた", "期待と違った", "改善の余地がある"]
}
```

## 📊 データ分析・可視化

```python
# scripts/analyze_dataset.py
import matplotlib.pyplot as plt
import seaborn as sns

def analyze_dataset(csv_path: str):
    df = pd.read_csv(csv_path)
    
    # 基本統計
    print(f"データ数: {len(df)}")
    print(f"ユニーク率: {df['tsukiuta'].nunique() / len(df):.2%}")
    
    # スタイル分布
    plt.figure(figsize=(12, 4))
    
    plt.subplot(1, 3, 1)
    df['style'].value_counts().plot(kind='bar')
    plt.title('スタイル分布')
    
    plt.subplot(1, 3, 2)
    df['theme'].value_counts().plot(kind='bar')
    plt.title('テーマ分布')
    
    plt.subplot(1, 3, 3)
    # 文字数分布
    df['impression_len'] = df['impression'].str.len()
    plt.hist(df['impression_len'], bins=20)
    plt.title('感想文字数分布')
    
    plt.tight_layout()
    plt.savefig('data/dataset_analysis.png')
    plt.show()
```

## 🔍 品質管理

### 自動品質チェック

```python
# src/quality_checker.py
import MeCab

class QualityChecker:
    def __init__(self):
        self.mecab = MeCab.Tagger()
        self.required_keywords = ['月', '光', '秋', '夜']
    
    def check_575_format(self, tsukiuta: str) -> bool:
        """5-7-5形式チェック"""
        parts = tsukiuta.split()
        if len(parts) != 3:
            return False
        
        counts = [self._count_mora(p) for p in parts]
        return counts == [5, 7, 5]
    
    def check_relevance(
        self, 
        impression: str, 
        tsukiuta: str
    ) -> float:
        """関連性スコア（0-1）"""
        # キーワード抽出
        imp_words = self._extract_keywords(impression)
        tsu_words = self._extract_keywords(tsukiuta)
        
        # 共通キーワード率
        common = set(imp_words) & set(tsu_words)
        if not imp_words:
            return 0.0
        
        return len(common) / len(imp_words)
    
    def check_venue_keywords(self, tsukiuta: str) -> bool:
        """会場キーワード含有チェック"""
        return any(kw in tsukiuta for kw in self.required_keywords)
```

## 💾 データ保存形式

### CSV形式
```csv
impression,tsukiuta,style,theme,quality_score
プロジェクションマッピングが綺麗だった,幻想の 光あふれて 秋の月,伝統的,プロジェクションマッピング,0.85
```

### JSON形式
```json
{
  "metadata": {
    "generated_at": "2024-01-01T00:00:00",
    "total_count": 5000,
    "generator_version": "1.0.0"
  },
  "data": [
    {
      "id": "sample_001",
      "impression": "プロジェクションマッピングが綺麗だった",
      "tsukiuta": "幻想の 光あふれて 秋の月",
      "style": "伝統的",
      "theme": "プロジェクションマッピング",
      "quality_score": 0.85
    }
  ]
}
```

## ⚡ パフォーマンス最適化

### 並列処理での高速化

```python
# src/parallel_generator.py
from concurrent.futures import ThreadPoolExecutor
import asyncio

async def generate_parallel(
    total_samples: int,
    max_workers: int = 5
) -> List[Dict]:
    """並列生成"""
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        batch_size = total_samples // max_workers
        
        for i in range(max_workers):
            future = executor.submit(
                generate_batch,
                batch_size
            )
            futures.append(future)
        
        results = []
        for future in futures:
            results.extend(future.result())
    
    return results
```

## 📌 次のステップ

データ生成が完了したら:

1. **評価アプリで品質確認** → [03_evaluation_app.md](./03_evaluation_app.md)
2. **設定調整** → [config_reference.md](./config_reference.md)
3. **問題解決** → [troubleshooting.md](./troubleshooting.md)

---
[← 環境構築](./01_setup.md) | [次へ: 評価アプリ →](./03_evaluation_app.md)