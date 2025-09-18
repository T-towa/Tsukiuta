#!/usr/bin/env python3
"""Vertex AI クライアント"""
import os
import logging
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from google.auth.exceptions import DefaultCredentialsError

load_dotenv()

logger = logging.getLogger(__name__)

class VertexAIClient:
    """Vertex AI API クライアント"""

    def __init__(self):
        """初期化"""
        self.project_id = os.getenv('GCP_PROJECT_ID')
        self.region = os.getenv('GCP_REGION', 'asia-northeast1')
        self.model_name = os.getenv('VERTEX_AI_MODEL', 'gemini-1.5-flash')

        if not self.project_id:
            raise ValueError("GCP_PROJECT_ID が設定されていません")

        self._initialize_vertex_ai()
        self._setup_generation_config()

    def _initialize_vertex_ai(self):
        """Vertex AI初期化"""
        try:
            vertexai.init(project=self.project_id, location=self.region)
            self.model = GenerativeModel(self.model_name)
            logger.info(f"Vertex AI initialized: {self.project_id}/{self.region}")
        except DefaultCredentialsError:
            raise Exception("Google Cloud認証が必要です。gcloud auth application-default login を実行してください")
        except Exception as e:
            raise Exception(f"Vertex AI初期化エラー: {str(e)}")

    def _setup_generation_config(self):
        """生成設定のセットアップ"""
        self.generation_config = GenerationConfig(
            temperature=float(os.getenv('VERTEX_AI_TEMPERATURE', 0.9)),
            max_output_tokens=int(os.getenv('VERTEX_AI_MAX_TOKENS', 1024)),
            top_p=float(os.getenv('VERTEX_AI_TOP_P', 0.95))
        )

    def generate_text(self, prompt: str, **kwargs) -> str:
        """テキスト生成"""
        try:
            # カスタム設定があれば適用
            config = self.generation_config
            if kwargs:
                config = GenerationConfig(
                    temperature=kwargs.get('temperature', self.generation_config.temperature),
                    max_output_tokens=kwargs.get('max_tokens', self.generation_config.max_output_tokens),
                    top_p=kwargs.get('top_p', self.generation_config.top_p)
                )

            response = self.model.generate_content(
                prompt,
                generation_config=config
            )

            return response.text

        except Exception as e:
            logger.error(f"テキスト生成エラー: {str(e)}")
            raise

    def generate_tsukiuta_batch(self, prompts: List[str], **kwargs) -> List[str]:
        """月歌バッチ生成"""
        results = []
        for prompt in prompts:
            try:
                result = self.generate_text(prompt, **kwargs)
                results.append(result)
            except Exception as e:
                logger.error(f"バッチ生成エラー (prompt: {prompt[:50]}...): {str(e)}")
                results.append("")

        return results

    def test_connection(self) -> bool:
        """接続テスト"""
        try:
            test_prompt = "こんにちは"
            response = self.generate_text(test_prompt)
            logger.info("Vertex AI接続テスト成功")
            return True
        except Exception as e:
            logger.error(f"Vertex AI接続テストエラー: {str(e)}")
            return False

if __name__ == "__main__":
    # テスト実行
    try:
        client = VertexAIClient()
        print("✅ VertexAIClient初期化成功")

        if client.test_connection():
            print("✅ Vertex AI接続テスト成功")

            # サンプル月歌生成
            prompt = """
5-7-5の月歌を1つ生成してください。
テーマ: 秋の夜、月明かり
スタイル: 伝統的
"""
            result = client.generate_text(prompt)
            print(f"サンプル生成結果:\n{result}")
        else:
            print("❌ Vertex AI接続テスト失敗")

    except Exception as e:
        print(f"❌ エラー: {str(e)}")