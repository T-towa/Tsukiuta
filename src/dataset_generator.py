#!/usr/bin/env python3
"""月歌データセット生成器"""
import os
import logging
import random
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import json
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

from src.utils.vertex_client import VertexAIClient

load_dotenv()

logger = logging.getLogger(__name__)

@dataclass
class TsukiutaSample:
    """月歌サンプルデータクラス"""
    id: str
    text: str
    theme: str
    style: str
    impression: str
    mora_count: Tuple[int, int, int]  # 5-7-5のモーラ数
    is_valid_575: bool
    quality_score: Optional[float] = None
    created_at: Optional[str] = None

class TsukiutaDatasetGenerator:
    """月歌データセット生成器"""

    def __init__(self):
        """初期化"""
        self.vertex_client = VertexAIClient()
        self.data_dir = Path(os.getenv('DATA_DIR', './data'))
        self.processed_dir = Path(os.getenv('PROCESSED_DATA_DIR', './data/processed'))

        # 生成設定
        self.styles = os.getenv('GENERATION_STYLES', '伝統的,現代的,ユーモラス,感動的,独創的,シンプル').split(',')
        self.themes = os.getenv('GENERATION_THEMES', 'プロジェクションマッピング,光の演出,体験コンテンツ,会場の雰囲気,月明かり,秋の夜').split(',')

        # データセットサイズ
        self.basic_size = int(os.getenv('BASIC_DATASET_SIZE', 5000))
        self.diverse_size = int(os.getenv('DIVERSE_DATASET_SIZE', 2500))
        self.evaluation_size = int(os.getenv('EVALUATION_DATASET_SIZE', 2500))
        self.rlhf_size = int(os.getenv('RLHF_DATASET_SIZE', 7500))

        self._setup_database()

    def _setup_database(self):
        """データベースセットアップ"""
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.processed_dir / 'tsukiuta_dataset.db'

        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS tsukiuta_samples (
                    id TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    theme TEXT NOT NULL,
                    style TEXT NOT NULL,
                    impression TEXT NOT NULL,
                    mora_count_5 INTEGER NOT NULL,
                    mora_count_7 INTEGER NOT NULL,
                    mora_count_5_end INTEGER NOT NULL,
                    is_valid_575 BOOLEAN NOT NULL,
                    quality_score REAL,
                    dataset_type TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            ''')

    def _create_prompt(self, theme: str, style: str) -> str:
        """プロンプト生成"""
        return f"""
あなたは日本の伝統的な詩歌に精通した詩人です。
以下の条件で5-7-5の月歌を1つ生成してください。

【条件】
- テーマ: {theme}
- スタイル: {style}
- 5-7-5の音律を厳密に守る
- 季節感や情景を大切にする
- 月や夜に関連する要素を含める

【出力形式】
月歌のみを出力してください。説明や注釈は不要です。

例:
秋月の
光さやかに
夜を照らす
"""

    def _create_impression_prompt(self, tsukiuta_text: str) -> str:
        """印象文生成プロンプト"""
        return f"""
以下の月歌から受ける印象や情景を50文字以内で表現してください。

月歌: {tsukiuta_text}

【出力条件】
- 50文字以内
- 月歌の持つ雰囲気や情景を的確に表現
- 詩的で美しい日本語で表現

例: 静寂な秋の夜に月光が優しく大地を包む幻想的な光景
"""

    def generate_basic_dataset(self, num_samples: int = None) -> List[TsukiutaSample]:
        """基本データセット生成"""
        if num_samples is None:
            num_samples = self.basic_size

        logger.info(f"基本データセット生成開始: {num_samples}サンプル")
        samples = []

        for i in range(num_samples):
            try:
                # ランダムにテーマとスタイルを選択
                theme = random.choice(self.themes)
                style = random.choice(self.styles)

                # 月歌生成
                prompt = self._create_prompt(theme, style)
                tsukiuta_text = self.vertex_client.generate_text(prompt)

                # 印象文生成
                impression_prompt = self._create_impression_prompt(tsukiuta_text)
                impression = self.vertex_client.generate_text(impression_prompt)

                # サンプル作成
                sample = TsukiutaSample(
                    id=f"basic_{i+1:06d}",
                    text=tsukiuta_text.strip(),
                    theme=theme,
                    style=style,
                    impression=impression.strip(),
                    mora_count=(0, 0, 0),  # MeCabで後で計算
                    is_valid_575=False,  # MeCabで後で検証
                    created_at=datetime.now().isoformat()
                )

                samples.append(sample)

                if (i + 1) % 100 == 0:
                    logger.info(f"進捗: {i+1}/{num_samples}")

            except Exception as e:
                logger.error(f"サンプル生成エラー (index: {i}): {str(e)}")
                continue

        logger.info(f"基本データセット生成完了: {len(samples)}サンプル")
        return samples

    def generate_diverse_dataset(self, num_samples: int = None) -> List[TsukiutaSample]:
        """多様性データセット生成"""
        if num_samples is None:
            num_samples = self.diverse_size

        logger.info(f"多様性データセット生成開始: {num_samples}サンプル")
        samples = []

        # より創造的な設定で生成
        creative_config = {
            'temperature': 1.0,
            'top_p': 0.95
        }

        for i in range(num_samples):
            try:
                theme = random.choice(self.themes)
                style = random.choice(self.styles)

                # より創造的なプロンプト
                prompt = f"""
{self._create_prompt(theme, style)}

【追加要求】
- 独創的で予想外の表現を使用
- 従来の月歌にはない新しい視点
- 現代的な感性も取り入れる
"""

                tsukiuta_text = self.vertex_client.generate_text(prompt, **creative_config)

                impression_prompt = self._create_impression_prompt(tsukiuta_text)
                impression = self.vertex_client.generate_text(impression_prompt)

                sample = TsukiutaSample(
                    id=f"diverse_{i+1:06d}",
                    text=tsukiuta_text.strip(),
                    theme=theme,
                    style=style,
                    impression=impression.strip(),
                    mora_count=(0, 0, 0),
                    is_valid_575=False,
                    created_at=datetime.now().isoformat()
                )

                samples.append(sample)

                if (i + 1) % 100 == 0:
                    logger.info(f"進捗: {i+1}/{num_samples}")

            except Exception as e:
                logger.error(f"多様性サンプル生成エラー (index: {i}): {str(e)}")
                continue

        logger.info(f"多様性データセット生成完了: {len(samples)}サンプル")
        return samples

    def save_samples(self, samples: List[TsukiutaSample], dataset_type: str):
        """サンプルをデータベースに保存"""
        logger.info(f"データベース保存開始: {len(samples)}サンプル ({dataset_type})")

        with sqlite3.connect(self.db_path) as conn:
            for sample in samples:
                conn.execute('''
                    INSERT OR REPLACE INTO tsukiuta_samples
                    (id, text, theme, style, impression, mora_count_5, mora_count_7,
                     mora_count_5_end, is_valid_575, quality_score, dataset_type, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    sample.id,
                    sample.text,
                    sample.theme,
                    sample.style,
                    sample.impression,
                    sample.mora_count[0],
                    sample.mora_count[1],
                    sample.mora_count[2],
                    sample.is_valid_575,
                    sample.quality_score,
                    dataset_type,
                    sample.created_at
                ))

        logger.info(f"データベース保存完了: {dataset_type}")

    def export_to_json(self, dataset_type: str = None) -> str:
        """JSONファイルにエクスポート"""
        output_file = self.processed_dir / f"tsukiuta_dataset_{dataset_type or 'all'}.json"

        with sqlite3.connect(self.db_path) as conn:
            if dataset_type:
                cursor = conn.execute(
                    "SELECT * FROM tsukiuta_samples WHERE dataset_type = ?",
                    (dataset_type,)
                )
            else:
                cursor = conn.execute("SELECT * FROM tsukiuta_samples")

            samples = []
            for row in cursor.fetchall():
                sample = {
                    'id': row[0],
                    'text': row[1],
                    'theme': row[2],
                    'style': row[3],
                    'impression': row[4],
                    'mora_count': [row[5], row[6], row[7]],
                    'is_valid_575': bool(row[8]),
                    'quality_score': row[9],
                    'dataset_type': row[10],
                    'created_at': row[11]
                }
                samples.append(sample)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(samples, f, ensure_ascii=False, indent=2)

        logger.info(f"JSONエクスポート完了: {output_file}")
        return str(output_file)

    def get_stats(self) -> Dict[str, Any]:
        """データセット統計情報"""
        stats = {}

        with sqlite3.connect(self.db_path) as conn:
            # 全体統計
            cursor = conn.execute("SELECT COUNT(*) FROM tsukiuta_samples")
            stats['total_samples'] = cursor.fetchone()[0]

            # データセットタイプ別
            cursor = conn.execute('''
                SELECT dataset_type, COUNT(*)
                FROM tsukiuta_samples
                GROUP BY dataset_type
            ''')
            stats['by_dataset_type'] = dict(cursor.fetchall())

            # テーマ別
            cursor = conn.execute('''
                SELECT theme, COUNT(*)
                FROM tsukiuta_samples
                GROUP BY theme
            ''')
            stats['by_theme'] = dict(cursor.fetchall())

            # スタイル別
            cursor = conn.execute('''
                SELECT style, COUNT(*)
                FROM tsukiuta_samples
                GROUP BY style
            ''')
            stats['by_style'] = dict(cursor.fetchall())

            # 5-7-5適合率
            cursor = conn.execute('''
                SELECT is_valid_575, COUNT(*)
                FROM tsukiuta_samples
                GROUP BY is_valid_575
            ''')
            valid_stats = dict(cursor.fetchall())
            if stats['total_samples'] > 0:
                stats['valid_575_rate'] = valid_stats.get(True, 0) / stats['total_samples']
            else:
                stats['valid_575_rate'] = 0.0

        return stats

if __name__ == "__main__":
    # テスト実行
    try:
        generator = TsukiutaDatasetGenerator()
        print("✅ TsukiutaDatasetGenerator初期化成功")

        # 小規模テスト生成
        test_samples = generator.generate_basic_dataset(5)
        print(f"✅ テストサンプル生成成功: {len(test_samples)}サンプル")

        if test_samples:
            print("\nサンプル例:")
            for i, sample in enumerate(test_samples[:2]):
                print(f"--- サンプル {i+1} ---")
                print(f"テーマ: {sample.theme}")
                print(f"スタイル: {sample.style}")
                print(f"月歌: {sample.text}")
                print(f"印象: {sample.impression}")
                print()

    except Exception as e:
        print(f"❌ エラー: {str(e)}")