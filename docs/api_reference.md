# API仕様

## 🌐 API概要

### ベースURL
```
http://localhost:8000
```

### 認証
現在のバージョンでは認証は不要です。
本番環境ではAPI キーによる認証を推奨します。

### レスポンス形式
すべてのAPIレスポンスはJSON形式で返されます。

## 📍 エンドポイント一覧

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/` | ヘルスチェック |
| POST | `/generate` | 単一月歌生成 |
| POST | `/generate/batch` | バッチ月歌生成 |
| GET | `/validate/{tsukiuta}` | 5-7-5形式検証 |
| GET | `/stats` | 統計情報取得 |
| POST | `/evaluate` | 月歌評価 |
| GET | `/models` | 利用可能モデル一覧 |
| POST | `/feedback` | フィードバック送信 |

## 🔍 エンドポイント詳細

### 1. ヘルスチェック

```http
GET /
```

**レスポンス例:**
```json
{
  "status": "healthy",
  "service": "tsukiuta-generator",
  "version": "1.0.0",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### 2. 単一月歌生成

```http
POST /generate
```

**リクエストボディ:**
```json
{
  "impression": "プロジェクションマッピングが綺麗だった",
  "num_candidates": 5,
  "temperature": 0.8,
  "style": "traditional"
}
```

**パラメータ:**
| 名前 | 型 | 必須 | 説明 |
|------|-----|------|------|
| impression | string | ✅ | 感想文（最大100文字） |
| num_candidates | integer | ❌ | 生成候補数（1-10, デフォルト: 5） |
| temperature | float | ❌ | 創造性（0.5-1.2, デフォルト: 0.8） |
| style | string | ❌ | スタイル（traditional/modern/creative） |

**レスポンス例:**
```json
{
  "tsukiuta": "幻想の 光あふれて 秋の月",
  "parts": {
    "kami": "幻想の",
    "naka": "光あふれて",
    "shimo": "秋の月"
  },
  "mora_counts": [5, 7, 5],
  "processing_time": 2.34,
  "timestamp": "2024-01-01T00:00:00Z",
  "metadata": {
    "model": "rlhf/final",
    "temperature": 0.8,
    "style": "traditional"
  }
}
```

**エラーレスポンス:**
```json
{
  "detail": "生成に失敗しました",
  "error_code": "GENERATION_FAILED",
  "suggestion": "入力を変更して再試行してください"
}
```

### 3. バッチ月歌生成

```http
POST /generate/batch
```

**リクエストボディ:**
```json
{
  "impressions": [
    "プロジェクションマッピングが綺麗だった",
    "体験コンテンツが楽しかった",
    "会場の雰囲気が素晴らしかった"
  ],
  "num_candidates": 3,
  "temperature": 0.8
}
```

**パラメータ:**
| 名前 | 型 | 必須 | 説明 |
|------|-----|------|------|
| impressions | array[string] | ✅ | 感想文のリスト（最大100件） |
| num_candidates | integer | ❌ | 各感想の生成候補数 |
| temperature | float | ❌ | 創造性 |

**レスポンス例:**
```json
{
  "results": [
    {
      "impression": "プロジェクションマッピングが綺麗だった",
      "tsukiuta": "幻想の 光あふれて 秋の月",
      "processing_time": 2.34
    },
    {
      "impression": "体験コンテンツが楽しかった",
      "tsukiuta": "月明かり 楽しき体験 心躍る",
      "processing_time": 2.15
    }
  ],
  "total_count": 2,
  "total_time": 4.49,
  "average_time": 2.25
}

### 4. 5-7-5形式検証

```http
GET /validate/{tsukiuta}
```

**パスパラメータ:**
- `tsukiuta`: 検証する月歌（URLエンコード必要）

**リクエスト例:**
```
GET /validate/幻想の%20光あふれて%20秋の月
```

**レスポンス例:**
```json
{
  "tsukiuta": "幻想の 光あふれて 秋の月",
  "is_valid": true,
  "parts": ["幻想の", "光あふれて", "秋の月"],
  "mora_counts": [5, 7, 5],
  "analysis": {
    "kami": {
      "text": "幻想の",
      "mora": 5,
      "reading": "げんそうの"
    },
    "naka": {
      "text": "光あふれて",
      "mora": 7,
      "reading": "ひかりあふれて"
    },
    "shimo": {
      "text": "秋の月",
      "mora": 5,
      "reading": "あきのつき"
    }
  }
}
```

### 5. 統計情報取得

```http
GET /stats
```

**レスポンス例:**
```json
{
  "cache_size": 234,
  "total_generations": 1532,
  "average_response_time": 2.45,
  "model_info": {
    "name": "rlhf/final",
    "device": "cuda",
    "parameters": "124M"
  },
  "uptime": 3600,
  "memory_usage": {
    "allocated": "2.3GB",
    "reserved": "3.0GB"
  }
}
```

### 6. 月歌評価

```http
POST /evaluate
```

**リクエストボディ:**
```json
{
  "impression": "プロジェクションマッピングが綺麗だった",
  "tsukiuta": "幻想の 光あふれて 秋の月",
  "ratings": {
    "format_575": 10,
    "relevance": 8,
    "creativity": 7,
    "naturalness": 9,
    "atmosphere": 8
  },
  "comment": "素晴らしい月歌です"
}
```

**レスポンス例:**
```json
{
  "evaluation_id": "eval_12345",
  "total_score": 8.4,
  "weighted_scores": {
    "format_575": 3.0,
    "relevance": 2.0,
    "creativity": 1.4,
    "naturalness": 1.35,
    "atmosphere": 0.8
  },
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### 7. 利用可能モデル一覧

```http
GET /models
```

**レスポンス例:**
```json
{
  "models": [
    {
      "id": "base",
      "name": "ベースモデル",
      "description": "初期訓練済みモデル",
      "version": "1.0.0",
      "performance": {
        "accuracy_575": 0.92,
        "avg_response_time": 3.2
      }
    },
    {
      "id": "rlhf-final",
      "name": "RLHF最終モデル",
      "description": "人間のフィードバックで最適化",
      "version": "1.2.0",
      "performance": {
        "accuracy_575": 0.97,
        "avg_response_time": 2.4
      },
      "is_default": true
    }
  ]
}
```

### 8. フィードバック送信

```http
POST /feedback
```

**リクエストボディ:**
```json
{
  "tsukiuta": "幻想の 光あふれて 秋の月",
  "impression": "プロジェクションマッピングが綺麗だった",
  "rating": 5,
  "feedback_type": "positive",
  "comment": "とても良い月歌でした"
}
```

**レスポンス例:**
```json
{
  "feedback_id": "fb_67890",
  "status": "received",
  "message": "フィードバックありがとうございました"
}
```

## 🔄 WebSocket API

### リアルタイム生成

```javascript
// WebSocket接続
const ws = new WebSocket('ws://localhost:8000/ws/generate');

// 接続確立
ws.onopen = () => {
  // リクエスト送信
  ws.send(JSON.stringify({
    type: 'generate',
    data: {
      impression: 'プロジェクションマッピングが綺麗だった',
      stream: true
    }
  }));
};

// メッセージ受信
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'partial') {
    // 部分的な結果
    console.log('生成中:', data.content);
  } else if (data.type === 'complete') {
    // 完成した月歌
    console.log('完成:', data.tsukiuta);
  }
};
```

## 🔐 認証（Supabase Auth）

### 認証フロー

1. **ユーザー登録/ログイン** → Supabase Auth
2. **JWTトークン取得** → アクセストークン
3. **APIリクエスト** → Bearerトークンとして送信
4. **トークン検証** → FastAPIで検証

### 認証が必要なエンドポイント

| エンドポイント | 認証 | 説明 |
|--------------|------|------|
| `/health` | ❌ | ヘルスチェック |
| `/generate` | ✅ | 月歌生成（要ログイン） |
| `/generate/batch` | ✅ | バッチ生成 |
| `/history` | ✅ | 生成履歴取得 |
| `/evaluate` | ✅ | 評価送信 |

### APIキー認証（ヘッダー）

```http
POST /api/v1/generate
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json
```

### Supabaseクライアント認証例

```javascript
// JavaScript/TypeScript
import { createClient } from '@supabase/supabase-js';

const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
);

// ログイン
const { data, error } = await supabase.auth.signInWithPassword({
  email: 'user@example.com',
  password: 'password'
});

// トークン取得
const token = data.session.access_token;

// APIリクエスト
const response = await fetch('https://api.your-domain.com/generate', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    impression: 'プロジェクションマッピングが綺麗だった'
  })
});
```

### レート制限（認証ユーザー）

| プラン | 制限 | 説明 |
|--------|------|------|
| Free | 100/日 | 無料プラン |
| Basic | 1000/日 | 基本プラン |
| Pro | 10000/日 | プロプラン |
| Enterprise | 無制限 | 企業プラン |

**レート制限ヘッダー:**
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

## 🌍 CORS設定

```python
# FastAPIでのCORS設定
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://example.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    max_age=3600
)
```

## 📦 SDK例

### Python SDK

```python
# tsukiuta_sdk.py
import requests
from typing import Optional, Dict

class TsukiutaClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def generate(
        self,
        impression: str,
        num_candidates: int = 5,
        temperature: float = 0.8
    ) -> Dict:
        """月歌を生成"""
        response = self.session.post(
            f"{self.base_url}/generate",
            json={
                "impression": impression,
                "num_candidates": num_candidates,
                "temperature": temperature
            }
        )
        response.raise_for_status()
        return response.json()
    
    def validate(self, tsukiuta: str) -> Dict:
        """5-7-5形式を検証"""
        response = self.session.get(
            f"{self.base_url}/validate/{tsukiuta}"
        )
        response.raise_for_status()
        return response.json()

# 使用例
client = TsukiutaClient()
result = client.generate("プロジェクションマッピングが綺麗だった")
print(result['tsukiuta'])
```

### JavaScript SDK

```javascript
// tsukiuta-sdk.js
class TsukiutaClient {
  constructor(baseUrl = 'http://localhost:8000') {
    this.baseUrl = baseUrl;
  }
  
  async generate(impression, options = {}) {
    const response = await fetch(`${this.baseUrl}/generate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        impression,
        num_candidates: options.numCandidates || 5,
        temperature: options.temperature || 0.8
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
  }
  
  async validate(tsukiuta) {
    const response = await fetch(
      `${this.baseUrl}/validate/${encodeURIComponent(tsukiuta)}`
    );
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
  }
}

// 使用例
const client = new TsukiutaClient();
client.generate('プロジェクションマッピングが綺麗だった')
  .then(result => console.log(result.tsukiuta));
```

## 🧪 API テスト

### cURL例

```bash
# 単一生成
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "impression": "プロジェクションマッピングが綺麗だった",
    "num_candidates": 5,
    "temperature": 0.8
  }'

# 検証
curl "http://localhost:8000/validate/幻想の%20光あふれて%20秋の月"

# 統計取得
curl "http://localhost:8000/stats"
```

### Postmanコレクション

```json
{
  "info": {
    "name": "Tsukiuta API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Generate Tsukiuta",
      "request": {
        "method": "POST",
        "header": [],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"impression\": \"プロジェクションマッピングが綺麗だった\"\n}",
          "options": {
            "raw": {
              "language": "json"
            }
          }
        },
        "url": {
          "raw": "{{base_url}}/generate",
          "host": ["{{base_url}}"],
          "path": ["generate"]
        }
      }
    }
  ]
}
```

## 📊 エラーコード一覧

| コード | 説明 | 対処法 |
|--------|------|--------|
| 400 | Bad Request | リクエスト形式を確認 |
| 401 | Unauthorized | APIキーを確認 |
| 403 | Forbidden | アクセス権限を確認 |
| 404 | Not Found | URLパスを確認 |
| 422 | Validation Error | パラメータを確認 |
| 429 | Too Many Requests | レート制限に達した |
| 500 | Internal Server Error | サーバーエラー |
| 503 | Service Unavailable | サービス一時停止中 |

## 📌 次のドキュメント

- [トラブルシューティング](./troubleshooting.md)
- [README](./README.md)

---
[← 設定ファイル](./config_reference.md) | [次へ: トラブルシューティング →](./troubleshooting.md)