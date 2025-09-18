# 設定ファイル詳細

## 📝 config.yaml 完全リファレンス

### 基本構造

```yaml
# config.yaml
project:
  name: "tsukiuta-generator"
  version: "1.0.0"
  description: "月歌生成AI with RLHF"
  author: "Your Team"
  created_at: "2024-01-01"

# 各セクションの詳細設定
vertex_ai: {...}
model: {...}
training: {...}
rlhf: {...}
dataset: {...}
evaluation: {...}
venue: {...}
performance: {...}
logging: {...}
```

## 🌐 Vertex AI設定

```yaml
vertex_ai:
  # GCPプロジェクトID（環境変数から取得）
  project_id: ${GCP_PROJECT_ID}
  
  # リージョン（東京）
  location: "asia-northeast1"
  
  # 使用モデル
  model_name: "gemini-1.5-flash"  # または "gemini-1.5-pro"
  
  # 生成パラメータ
  generation_config:
    temperature: 0.9          # 創造性（0.0-1.0）
    max_output_tokens: 1024   # 最大出力トークン数
    top_p: 0.95              # nucleus sampling
    top_k: 40                # top-k sampling
    
  # 安全性設定（表現の自由度を確保）
  safety_settings:
    harm_block_threshold: "BLOCK_ONLY_HIGH"
    categories:
      - "HARM_CATEGORY_HARASSMENT"
      - "HARM_CATEGORY_HATE_SPEECH"
      - "HARM_CATEGORY_SEXUALLY_EXPLICIT"
      - "HARM_CATEGORY_DANGEROUS_CONTENT"
  
  # API制限
  rate_limit:
    requests_per_minute: 60
    retry_count: 3
    retry_delay: 1.0  # 秒

## 🗄️ Supabase設定

```yaml
supabase:
  # 接続情報
  url: ${SUPABASE_URL}
  anon_key: ${SUPABASE_ANON_KEY}
  service_key: ${SUPABASE_SERVICE_KEY}  # サーバーサイド用
  
  # 認証設定
  auth:
    jwt_secret: ${SUPABASE_JWT_SECRET}
    jwt_algorithm: "HS256"
    access_token_expire_minutes: 60
  
  # データベース設定
  database:
    schema: "public"
    pool_size: 10
    max_overflow: 20
    pool_timeout: 30
    
  # テーブル名
  tables:
    profiles: "profiles"
    generations: "generations"
    evaluations: "evaluations"
    favorites: "favorites"
  
  # RLS (Row Level Security)
  rls_enabled: true
  
  # リアルタイム設定
  realtime:
    enabled: true
    channels:
      - "generations"
      - "evaluations"

## ☁️ Cloud Run設定

```yaml
cloud_run:
  # サービス設定
  service_name: "tsukiuta-api"
  region: "asia-northeast1"
  platform: "managed"
  
  # リソース設定
  resources:
    memory: "2Gi"
    cpu: "2"
    timeout: 60  # 秒
    
  # スケーリング設定
  scaling:
    min_instances: 1
    max_instances: 10
    concurrency: 100
    
  # 環境変数
  environment:
    PORT: 8080
    LOG_LEVEL: "INFO"
    
  # ヘルスチェック
  health_check:
    path: "/health"
    interval: 30
    timeout: 10
    failure_threshold: 3
```

## 🤖 モデル設定

```yaml
model:
  # ベースモデル選択
  base_model: "rinna/japanese-gpt2-medium"
  # 代替: "cyberagent/open-calm-small"
  
  # トークナイザー設定
  tokenizer:
    max_length: 128
    padding: "max_length"
    truncation: true
  
  # 特殊トークン
  special_tokens:
    structure:
      - "[INPUT]"      # 入力開始
      - "[OUTPUT]"     # 出力開始
      - "[KAMI5]"      # 上の句（5音）
      - "[NAKA7]"      # 中の句（7音）
      - "[SHIMO5]"     # 下の句（5音）
      - "[SEP]"        # 区切り
      - "[PAD]"        # パディング
    
    quality:
      - "[GOOD]"       # 高評価
      - "[NEUTRAL]"    # 中評価
      - "[BAD]"        # 低評価
    
    style:
      - "[TRAD]"       # 伝統的
      - "[MODERN]"     # 現代的
      - "[CREATIVE]"   # 創造的
      - "[HUMOR]"      # ユーモア
  
  # モデルアーキテクチャ
  architecture:
    hidden_size: 768
    num_hidden_layers: 12
    num_attention_heads: 12
    intermediate_size: 3072
```

## 🎓 訓練設定

```yaml
training:
  # ベースモデル訓練
  base:
    num_epochs: 5
    batch_size: 8
    learning_rate: 5e-5
    warmup_steps: 500
    weight_decay: 0.01
    gradient_accumulation_steps: 2
    fp16: true  # GPU使用時
    
  # 訓練戦略
  strategy:
    save_strategy: "steps"
    save_steps: 1000
    eval_strategy: "steps"
    eval_steps: 500
    logging_steps: 100
    load_best_model_at_end: true
    metric_for_best_model: "loss"
    greater_is_better: false
  
  # データローダー
  dataloader:
    num_workers: 4
    pin_memory: true
    shuffle: true
```

## 🚀 RLHF設定

```yaml
rlhf:
  # PPO (Proximal Policy Optimization)
  ppo:
    # バッチ設定
    batch_size: 32
    mini_batch_size: 4
    gradient_accumulation_steps: 2
    
    # 学習パラメータ
    learning_rate: 1e-5
    ppo_epochs: 4
    max_grad_norm: 0.5
    cliprange: 0.2           # クリッピング範囲
    cliprange_value: 0.2
    value_loss_coef: 0.1     # 価値関数損失の重み
    target_kl: 0.01          # KLダイバージェンス目標
    
    # 報酬設定
    reward:
      format_bonus: 0.2      # 5-7-5形式ボーナス
      format_penalty: -0.3   # 形式違反ペナルティ
      invalid_penalty: -0.5  # 無効生成ペナルティ
  
  # 報酬モデル
  reward_model:
    learning_rate: 2e-5
    batch_size: 16
    epochs: 3
    warmup_ratio: 0.1
    
    # 損失関数
    loss_function: "mse"  # または "cross_entropy"
    
    # 評価基準の重み
    criteria_weights:
      format_575: 0.30
      relevance: 0.25
      creativity: 0.20
      naturalness: 0.15
      atmosphere: 0.10
```

## 📊 データセット設定

```yaml
dataset:
  # 目標データ数
  target_total: 15000
  
  # 内訳
  breakdown:
    initial_training: 5000
    human_evaluation: 2500
    rlhf_training: 7500
  
  # データ生成設定
  generation:
    num_samples_per_batch: 50
    num_batches: 100
    max_retries: 3
    
    # 多様性設定
    diversity_styles:
      - "伝統的な月歌"
      - "現代的な月歌"
      - "ユーモラスな月歌"
      - "感動的な月歌"
      - "独創的な月歌"
      - "シンプルな月歌"
    
    # 感情分布
    emotion_distribution:
      positive: 0.60
      neutral: 0.25
      negative: 0.15
  
  # データ分割
  split_ratio:
    train: 0.8
    validation: 0.1
    test: 0.1
  
  # 品質基準
  quality_criteria:
    min_575_accuracy: 0.95
    min_relevance_score: 0.70
    max_duplication_rate: 0.05
```

## 📝 評価設定

```yaml
evaluation:
  # アノテーション設定
  annotation:
    samples_per_session: 20
    min_annotations_per_sample: 3
    annotation_interface: "streamlit"
    
    # 評価モード
    modes:
      individual: true  # 個別評価
      pairwise: true   # ペア比較
      batch: true      # 一括評価
  
  # 評価基準
  criteria:
    format_575:
      weight: 0.30
      description: "5-7-5形式の遵守"
      scale: [0, 10]
      
    relevance:
      weight: 0.25
      description: "入力感想との関連性"
      scale: [0, 10]
      
    creativity:
      weight: 0.20
      description: "創造性・独自性"
      scale: [0, 10]
      
    naturalness:
      weight: 0.15
      description: "日本語の自然さ"
      scale: [0, 10]
      
    venue_fit:
      weight: 0.10
      description: "会場雰囲気との適合性"
      scale: [0, 10]
  
  # 品質メトリクス
  metrics:
    inter_rater_agreement: 0.70  # 評価者間一致率
    confidence_level: 0.95        # 信頼水準
```

## 🌙 会場設定

```yaml
venue:
  # 月見光路会場キーワード
  keywords:
    # 必須キーワード
    primary:
      - "月"
      - "光"
      - "秋"
      - "夜"
    
    # 副次キーワード
    secondary:
      - "明かり"
      - "灯り"
      - "影"
      - "風"
      - "星"
      - "雲"
    
    # 現代要素
    modern:
      - "LED"
      - "プロジェクション"
      - "デジタル"
      - "アート"
      - "インタラクティブ"
  
  # テーマカテゴリ
  themes:
    traditional:
      - "月見"
      - "秋祭り"
      - "伝統"
      - "和"
      - "風情"
    
    modern:
      - "プロジェクションマッピング"
      - "インタラクティブ展示"
      - "体験型コンテンツ"
      - "デジタルアート"
      - "光の演出"
    
    emotional:
      - "感動"
      - "幻想"
      - "癒し"
      - "賑わい"
      - "驚き"
```

## ⚡ パフォーマンス設定

```yaml
performance:
  # 応答時間
  max_response_time: 10  # 秒
  target_response_time: 5  # 秒
  
  # 並列処理
  parallel:
    enabled: true
    max_workers: 4
    batch_size: 32
  
  # GPU設定
  gpu:
    enabled: true
    device_ids: [0]  # 使用するGPU ID
    mixed_precision: true  # FP16使用
    
  # キャッシュ
  cache:
    enabled: true
    max_size: 1000  # 最大エントリ数
    ttl: 3600  # 秒（1時間）
    
  # 最適化
  optimization:
    use_onnx: false  # ONNX変換
    quantization: false  # 量子化
    pruning: false  # プルーニング
```

## 📝 ロギング設定

```yaml
logging:
  # ログレベル
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  
  # ログ出力先
  handlers:
    console:
      enabled: true
      format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    file:
      enabled: true
      path: "logs/tsukiuta.log"
      max_size: "10MB"
      backup_count: 5
    
    tensorboard:
      enabled: true
      log_dir: "logs/tensorboard"
    
    wandb:
      enabled: false
      project: "tsukiuta-generator"
      entity: "your-team"
  
  # メトリクスログ
  metrics:
    log_interval: 100  # ステップ
    metrics_to_log:
      - "loss"
      - "reward"
      - "kl_divergence"
      - "generation_time"
```

## 🔧 環境別設定

### development.yaml

```yaml
# 開発環境用設定
extends: config.yaml

model:
  base_model: "rinna/japanese-gpt2-small"  # 軽量版

training:
  base:
    num_epochs: 2
    batch_size: 4

performance:
  gpu:
    enabled: false  # CPU使用

logging:
  level: "DEBUG"
```

### production.yaml

```yaml
# 本番環境用設定
extends: config.yaml

performance:
  max_response_time: 5
  parallel:
    max_workers: 8
  
  cache:
    max_size: 10000
    ttl: 7200

logging:
  level: "WARNING"
  handlers:
    wandb:
      enabled: true
```

## 🚀 設定の読み込み

```python
# src/utils/config.py
import yaml
import os
from typing import Dict, Any

class Config:
    """設定管理クラス"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config = self.load_config(config_path)
        self.resolve_env_vars()
    
    def load_config(self, path: str) -> Dict[str, Any]:
        """設定ファイル読み込み"""
        with open(path, 'r') as f:
            config = yaml.safe_load(f)
        
        # extends処理
        if 'extends' in config:
            base_config = self.load_config(config['extends'])
            base_config.update(config)
            config = base_config
        
        return config
    
    def resolve_env_vars(self):
        """環境変数解決"""
        def resolve(obj):
            if isinstance(obj, str) and obj.startswith('${') and obj.endswith('}'):
                env_var = obj[2:-1]
                return os.environ.get(env_var, obj)
            elif isinstance(obj, dict):
                return {k: resolve(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [resolve(item) for item in obj]
            return obj
        
        self.config = resolve(self.config)
    
    def get(self, key: str, default=None):
        """設定値取得"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        
        return value if value is not None else default

# 使用例
config = Config("config.yaml")
model_name = config.get("model.base_model")
batch_size = config.get("training.base.batch_size", default=8)
```

## 📌 次のドキュメント

- [API仕様](./api_reference.md)
- [トラブルシューティング](./troubleshooting.md)

---
[← 推論・デプロイ](./05_inference.md) | [次へ: API仕様 →](./api_reference.md)