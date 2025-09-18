# 04. モデル訓練（RLHF）

## 🎯 訓練概要

### 訓練フェーズ
1. **ベースモデル訓練**: 初期データで事前学習
2. **報酬モデル訓練**: 人間評価から報酬関数学習
3. **PPO訓練**: 強化学習で最適化

### 使用モデル
- **ベース**: rinna/japanese-gpt2-medium
- **特殊トークン**: [KAMI5], [NAKA7], [SHIMO5]

## 🚀 ベースモデル訓練

### データ準備

```python
# src/prepare_training_data.py
import pandas as pd
from transformers import AutoTokenizer
from datasets import Dataset, DatasetDict

class TrainingDataPreparer:
    def __init__(self, model_name: str = "rinna/japanese-gpt2-medium"):
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        
        # 特殊トークン追加
        special_tokens = {
            'additional_special_tokens': [
                '[INPUT]', '[OUTPUT]',
                '[KAMI5]', '[NAKA7]', '[SHIMO5]',
                '[SEP]', '[PAD]'
            ]
        }
        self.tokenizer.add_special_tokens(special_tokens)
    
    def format_example(self, impression: str, tsukiuta: str) -> str:
        """訓練用フォーマットに変換"""
        parts = tsukiuta.split()
        
        if len(parts) == 3:
            return (
                f"[INPUT]{impression}"
                f"[OUTPUT][KAMI5]{parts[0]}"
                f"[NAKA7]{parts[1]}"
                f"[SHIMO5]{parts[2]}[SEP]"
            )
        return f"[INPUT]{impression}[OUTPUT]{tsukiuta}[SEP]"
    
    def prepare_dataset(
        self,
        train_csv: str,
        val_csv: str
    ) -> DatasetDict:
        """データセット準備"""
        
        # CSV読み込み
        train_df = pd.read_csv(train_csv)
        val_df = pd.read_csv(val_csv)
        
        # フォーマット変換
        train_texts = [
            self.format_example(row['impression'], row['tsukiuta'])
            for _, row in train_df.iterrows()
        ]
        val_texts = [
            self.format_example(row['impression'], row['tsukiuta'])
            for _, row in val_df.iterrows()
        ]
        
        # トークナイズ
        def tokenize(examples):
            return self.tokenizer(
                examples['text'],
                padding='max_length',
                truncation=True,
                max_length=128
            )
        
        # Dataset作成
        train_dataset = Dataset.from_dict({'text': train_texts})
        val_dataset = Dataset.from_dict({'text': val_texts})
        
        train_dataset = train_dataset.map(tokenize, batched=True)
        val_dataset = val_dataset.map(tokenize, batched=True)
        
        return DatasetDict({
            'train': train_dataset,
            'validation': val_dataset
        })
```

### ベースモデル訓練

```python
# src/train_base_model.py
from transformers import (
    AutoModelForCausalLM,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling
)
import torch

class BaseModelTrainer:
    def __init__(self, model_name: str = "rinna/japanese-gpt2-medium"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # モデル初期化
        self.model = AutoModelForCausalLM.from_pretrained(model_name)
        self.model.to(self.device)
        
        # トークナイザー
        from prepare_training_data import TrainingDataPreparer
        preparer = TrainingDataPreparer(model_name)
        self.tokenizer = preparer.tokenizer
        
        # モデルのトークン埋め込みをリサイズ
        self.model.resize_token_embeddings(len(self.tokenizer))
    
    def train(
        self,
        train_dataset,
        val_dataset,
        output_dir: str = "models/base"
    ):
        """ベースモデル訓練"""
        
        # 訓練引数
        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=5,
            per_device_train_batch_size=8,
            per_device_eval_batch_size=8,
            warmup_steps=500,
            weight_decay=0.01,
            logging_dir=f"{output_dir}/logs",
            logging_steps=100,
            save_steps=1000,
            eval_steps=500,
            evaluation_strategy="steps",
            save_strategy="steps",
            load_best_model_at_end=True,
            metric_for_best_model="loss",
            fp16=torch.cuda.is_available(),
            gradient_accumulation_steps=2,
            learning_rate=5e-5,
        )
        
        # データコレーター
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False
        )
        
        # トレーナー
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            data_collator=data_collator,
            tokenizer=self.tokenizer
        )
        
        # 訓練実行
        print("🚂 ベースモデル訓練開始...")
        trainer.train()
        
        # 保存
        trainer.save_model()
        self.tokenizer.save_pretrained(output_dir)
        
        print(f"✅ モデル保存完了: {output_dir}")
```

## 🏆 報酬モデル訓練

### 報酬モデル実装

```python
# src/reward_model.py
import torch
import torch.nn as nn
from transformers import AutoModel
from typing import Dict

class TsukiutaRewardModel(nn.Module):
    """月歌評価用報酬モデル"""
    
    def __init__(self, base_model_name: str):
        super().__init__()
        
        # ベースモデル
        self.base_model = AutoModel.from_pretrained(base_model_name)
        hidden_size = self.base_model.config.hidden_size
        
        # 報酬予測ヘッド
        self.reward_head = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_size // 2, 1),
            nn.Sigmoid()  # 0-1の範囲
        )
    
    def forward(self, input_ids, attention_mask):
        # ベースモデルで特徴抽出
        outputs = self.base_model(
            input_ids=input_ids,
            attention_mask=attention_mask
        )
        
        # プーリング（最終層の平均）
        hidden_states = outputs.last_hidden_state
        pooled = hidden_states.mean(dim=1)
        
        # 報酬予測
        reward = self.reward_head(pooled)
        
        return reward.squeeze()
```

### 報酬モデル訓練

```python
# src/train_reward_model.py
import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split
import json

class RewardDataset(Dataset):
    """報酬モデル用データセット"""
    
    def __init__(self, annotations_file: str, tokenizer, max_length=128):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.data = self.load_annotations(annotations_file)
    
    def load_annotations(self, file_path: str):
        """評価データ読み込み"""
        df = pd.read_csv(file_path)
        
        data = []
        for _, row in df.iterrows():
            # 正規化されたスコア (0-1)
            score = row['total_score'] / 10.0
            
            data.append({
                'impression': row['impression'],
                'tsukiuta': row['tsukiuta'],
                'reward': score
            })
        
        return data
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        
        # フォーマット
        text = f"[INPUT]{item['impression']}[OUTPUT]{item['tsukiuta']}"
        
        # トークナイズ
        encoding = self.tokenizer(
            text,
            truncation=True,
            padding='max_length',
            max_length=self.max_length,
            return_tensors='pt'
        )
        
        return {
            'input_ids': encoding['input_ids'].squeeze(),
            'attention_mask': encoding['attention_mask'].squeeze(),
            'reward': torch.tensor(item['reward'], dtype=torch.float)
        }

class RewardModelTrainer:
    """報酬モデル訓練クラス"""
    
    def __init__(self, base_model_path: str):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # トークナイザー
        from transformers import AutoTokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(base_model_path)
        
        # 報酬モデル
        from reward_model import TsukiutaRewardModel
        self.model = TsukiutaRewardModel(base_model_path)
        self.model.to(self.device)
    
    def train(
        self,
        annotations_file: str,
        output_dir: str = "models/reward",
        epochs: int = 3,
        batch_size: int = 16,
        learning_rate: float = 2e-5
    ):
        """報酬モデル訓練"""
        
        # データセット準備
        dataset = RewardDataset(annotations_file, self.tokenizer)
        
        # 訓練・検証分割
        train_size = int(0.9 * len(dataset))
        val_size = len(dataset) - train_size
        train_dataset, val_dataset = torch.utils.data.random_split(
            dataset, [train_size, val_size]
        )
        
        # データローダー
        train_loader = DataLoader(
            train_dataset, 
            batch_size=batch_size, 
            shuffle=True
        )
        val_loader = DataLoader(
            val_dataset, 
            batch_size=batch_size, 
            shuffle=False
        )
        
        # オプティマイザと損失関数
        optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=learning_rate
        )
        criterion = nn.MSELoss()
        
        # 訓練ループ
        print("🏆 報酬モデル訓練開始...")
        best_val_loss = float('inf')
        
        for epoch in range(epochs):
            # 訓練
            self.model.train()
            train_loss = 0
            
            for batch in train_loader:
                input_ids = batch['input_ids'].to(self.device)
                attention_mask = batch['attention_mask'].to(self.device)
                rewards = batch['reward'].to(self.device)
                
                optimizer.zero_grad()
                
                # 予測
                predicted_rewards = self.model(input_ids, attention_mask)
                loss = criterion(predicted_rewards, rewards)
                
                loss.backward()
                optimizer.step()
                
                train_loss += loss.item()
            
            # 検証
            self.model.eval()
            val_loss = 0
            
            with torch.no_grad():
                for batch in val_loader:
                    input_ids = batch['input_ids'].to(self.device)
                    attention_mask = batch['attention_mask'].to(self.device)
                    rewards = batch['reward'].to(self.device)
                    
                    predicted_rewards = self.model(input_ids, attention_mask)
                    loss = criterion(predicted_rewards, rewards)
                    
                    val_loss += loss.item()
            
            # ログ出力
            avg_train_loss = train_loss / len(train_loader)
            avg_val_loss = val_loss / len(val_loader)
            
            print(f"Epoch {epoch+1}/{epochs}")
            print(f"  Train Loss: {avg_train_loss:.4f}")
            print(f"  Val Loss: {avg_val_loss:.4f}")
            
            # ベストモデル保存
            if avg_val_loss < best_val_loss:
                best_val_loss = avg_val_loss
                torch.save(
                    self.model.state_dict(),
                    f"{output_dir}/reward_model.pt"
                )
        
        print(f"✅ 報酬モデル保存完了: {output_dir}")

## 🚀 RLHF (PPO) 訓練

### PPO訓練実装

```python
# src/train_ppo.py
from transformers import AutoModelForCausalLM
from trl import PPOTrainer, PPOConfig, AutoModelForCausalLMWithValueHead
import torch
from typing import List
import numpy as np

class RLHFTrainer:
    """PPOによるRLHF訓練"""
    
    def __init__(
        self,
        base_model_path: str = "models/base",
        reward_model_path: str = "models/reward"
    ):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # トークナイザー
        from transformers import AutoTokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(base_model_path)
        
        # PPO用モデル（Value Head付き）
        self.model = AutoModelForCausalLMWithValueHead.from_pretrained(
            base_model_path
        )
        self.model.to(self.device)
        
        # 報酬モデル読み込み
        from reward_model import TsukiutaRewardModel
        self.reward_model = TsukiutaRewardModel(base_model_path)
        self.reward_model.load_state_dict(
            torch.load(f"{reward_model_path}/reward_model.pt")
        )
        self.reward_model.to(self.device)
        self.reward_model.eval()
        
        # PPO設定
        self.ppo_config = PPOConfig(
            batch_size=32,
            mini_batch_size=4,
            gradient_accumulation_steps=2,
            ppo_epochs=4,
            learning_rate=1e-5,
            cliprange=0.2,
            vf_coef=0.1,
            max_grad_norm=0.5,
            target_kl=0.01
        )
        
        # PPOトレーナー
        self.ppo_trainer = PPOTrainer(
            config=self.ppo_config,
            model=self.model,
            tokenizer=self.tokenizer
        )
    
    def compute_reward(self, impression: str, tsukiuta: str) -> float:
        """報酬計算"""
        text = f"[INPUT]{impression}[OUTPUT]{tsukiuta}"
        
        encoding = self.tokenizer(
            text,
            truncation=True,
            padding='max_length',
            max_length=128,
            return_tensors='pt'
        ).to(self.device)
        
        with torch.no_grad():
            reward = self.reward_model(
                encoding['input_ids'],
                encoding['attention_mask']
            )
        
        return reward.item()
    
    def validate_575(self, tsukiuta: str) -> bool:
        """5-7-5形式チェック"""
        import MeCab
        mecab = MeCab.Tagger()
        
        parts = tsukiuta.split()
        if len(parts) != 3:
            return False
        
        expected = [5, 7, 5]
        for i, part in enumerate(parts):
            node = mecab.parseToNode(part)
            count = 0
            while node:
                features = node.feature.split(',')
                if len(features) > 7 and features[7] != '*':
                    yomi = features[7]
                    # 拗音を考慮
                    import re
                    yomi = re.sub(r'[ャュョァィゥェォ]', '', yomi)
                    count += len(yomi)
                node = node.next
            
            if count != expected[i]:
                return False
        
        return True
    
    def train_step(self, queries: List[str]):
        """PPO訓練ステップ"""
        
        # クエリのトークナイズ
        query_tensors = []
        for query in queries:
            tokens = self.tokenizer(
                query, 
                return_tensors="pt"
            )['input_ids'].squeeze()
            query_tensors.append(tokens.to(self.device))
        
        # 応答生成
        response_tensors = []
        for query_tensor in query_tensors:
            response = self.model.generate(
                query_tensor.unsqueeze(0),
                max_new_tokens=50,
                temperature=0.8,
                do_sample=True,
                pad_token_id=self.tokenizer.pad_token_id
            )
            response_tensors.append(
                response.squeeze()[len(query_tensor):]
            )
        
        # 報酬計算
        rewards = []
        for query, response in zip(queries, response_tensors):
            # デコード
            response_text = self.tokenizer.decode(
                response, 
                skip_special_tokens=False
            )
            
            # 月歌抽出
            tsukiuta = self.extract_tsukiuta(response_text)
            
            if tsukiuta:
                # 感想抽出
                impression = query.split("[INPUT]")[1].split("[OUTPUT]")[0]
                
                # 基本報酬
                reward = self.compute_reward(impression, tsukiuta)
                
                # 5-7-5ボーナス/ペナルティ
                if self.validate_575(tsukiuta):
                    reward += 0.2
                else:
                    reward -= 0.3
            else:
                reward = -0.5
            
            rewards.append(torch.tensor(reward))
        
        # PPO更新
        stats = self.ppo_trainer.step(
            query_tensors, 
            response_tensors, 
            rewards
        )
        
        return stats
    
    def extract_tsukiuta(self, text: str) -> str:
        """月歌抽出"""
        import re
        
        # [KAMI5]...[NAKA7]...[SHIMO5]形式
        pattern = r'\[KAMI5\]([^\[]+)\[NAKA7\]([^\[]+)\[SHIMO5\]([^\[]+)'
        match = re.search(pattern, text)
        
        if match:
            return f"{match.group(1).strip()} {match.group(2).strip()} {match.group(3).strip()}"
        
        return ""
    
    def train(
        self, 
        num_steps: int = 1000,
        output_dir: str = "models/rlhf"
    ):
        """RLHF訓練実行"""
        
        print("🚀 RLHF訓練開始...")
        
        # 訓練用クエリ準備
        import pandas as pd
        df = pd.read_csv("data/processed/train.csv")
        impressions = df['impression'].tolist()
        
        for step in range(num_steps):
            # バッチサンプリング
            batch_size = self.ppo_config.batch_size
            batch_impressions = np.random.choice(
                impressions, 
                batch_size
            )
            
            # クエリ作成
            queries = [
                f"[INPUT]{imp}[OUTPUT]" 
                for imp in batch_impressions
            ]
            
            # PPOステップ
            stats = self.train_step(queries)
            
            # ログ出力
            if step % 10 == 0:
                print(f"Step {step}/{num_steps}")
                print(f"  Mean reward: {stats['ppo/mean_scores']:.4f}")
                print(f"  Mean KL: {stats['ppo/mean_non_score_reward']:.4f}")
            
            # 定期保存
            if step % 100 == 0 and step > 0:
                self.model.save_pretrained(f"{output_dir}/checkpoint-{step}")
                self.tokenizer.save_pretrained(f"{output_dir}/checkpoint-{step}")
        
        # 最終保存
        self.model.save_pretrained(f"{output_dir}/final")
        self.tokenizer.save_pretrained(f"{output_dir}/final")
        
        print(f"✅ RLHF訓練完了: {output_dir}")
```

## 📊 訓練モニタリング

### TensorBoard設定

```python
# src/utils/monitoring.py
from torch.utils.tensorboard import SummaryWriter
import numpy as np

class TrainingMonitor:
    def __init__(self, log_dir: str = "logs"):
        self.writer = SummaryWriter(log_dir)
        self.step = 0
    
    def log_metrics(self, metrics: dict, prefix: str = "train"):
        """メトリクスログ"""
        for key, value in metrics.items():
            self.writer.add_scalar(
                f"{prefix}/{key}", 
                value, 
                self.step
            )
        self.step += 1
    
    def log_reward_distribution(self, rewards: list):
        """報酬分布"""
        self.writer.add_histogram(
            "rewards/distribution",
            np.array(rewards),
            self.step
        )
    
    def close(self):
        self.writer.close()
```

起動:
```bash
tensorboard --logdir logs
```

## 🔧 訓練実行スクリプト

### 完全パイプライン

```bash
#!/bin/bash
# scripts/train_pipeline.sh

echo "🚂 月歌生成AI 訓練パイプライン"

# 1. データ準備
echo "📊 データ準備中..."
python src/prepare_training_data.py \
    --train data/processed/train.csv \
    --val data/processed/val.csv

# 2. ベースモデル訓練
echo "🤖 ベースモデル訓練中..."
python src/train_base_model.py \
    --output models/base \
    --epochs 5

# 3. 報酬モデル訓練
echo "🏆 報酬モデル訓練中..."
python src/train_reward_model.py \
    --annotations data/annotated/evaluations.csv \
    --output models/reward

# 4. RLHF訓練
echo "🚀 RLHF訓練中..."
python src/train_ppo.py \
    --base models/base \
    --reward models/reward \
    --output models/rlhf \
    --steps 1000

echo "✅ 訓練完了！"
```

## 📈 評価とテスト

```python
# src/evaluate_model.py
def evaluate_model(model_path: str, test_file: str):
    """モデル評価"""
    from tsukiuta_generator import TsukiutaGenerator
    import pandas as pd
    
    # ジェネレーター初期化
    generator = TsukiutaGenerator(model_path)
    
    # テストデータ読み込み
    df = pd.read_csv(test_file)
    
    results = []
    for _, row in df.iterrows():
        # 生成
        generated = generator.generate(row['impression'])
        
        # 5-7-5チェック
        is_575 = generator.validate_575(generated)
        
        results.append({
            'impression': row['impression'],
            'expected': row['tsukiuta'],
            'generated': generated,
            'is_575': is_575
        })
    
    # メトリクス計算
    results_df = pd.DataFrame(results)
    accuracy_575 = results_df['is_575'].mean()
    
    print(f"5-7-5形式精度: {accuracy_575:.2%}")
    
    return results_df
```

## 📌 次のステップ

モデル訓練が完了したら:

1. **推論・デプロイ** → [05_inference.md](./05_inference.md)
2. **API実装** → [api_reference.md](./api_reference.md)
3. **トラブル対応** → [troubleshooting.md](./troubleshooting.md)

---
[← 評価アプリ](./03_evaluation_app.md) | [次へ: 推論・デプロイ →](./05_inference.md)
                '