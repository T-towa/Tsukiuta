#!/usr/bin/env python3
"""MeCab ユーティリティ"""
import os
import re
import logging
from typing import List, Tuple, Optional, Dict, Any
from dotenv import load_dotenv

try:
    import MeCab
except ImportError:
    raise ImportError("MeCab がインストールされていません。pip install mecab-python3 を実行してください。")

load_dotenv()

logger = logging.getLogger(__name__)

class MeCabMoraCounter:
    """MeCab を使用したモーラ数カウンター"""

    def __init__(self):
        """初期化"""
        self.mecab_dic_path = os.getenv('MECAB_DIC_PATH', '/usr/local/lib/mecab/dic/ipadic')
        self._initialize_mecab()
        self._setup_mora_mapping()

    def _initialize_mecab(self):
        """MeCab初期化"""
        try:
            # 辞書パスを指定してMeCab初期化
            if os.path.exists(self.mecab_dic_path):
                self.tagger = MeCab.Tagger(f'-d {self.mecab_dic_path}')
            else:
                # デフォルト辞書を使用
                self.tagger = MeCab.Tagger()

            # パーシングモード設定
            self.tagger.parse('')  # ダミー実行で初期化
            logger.info("MeCab初期化成功")

        except Exception as e:
            logger.error(f"MeCab初期化エラー: {str(e)}")
            raise

    def _setup_mora_mapping(self):
        """モーラマッピング設定"""
        # ひらがなモーラマップ
        self.hiragana_mora = {
            'あ': 1, 'い': 1, 'う': 1, 'え': 1, 'お': 1,
            'か': 1, 'き': 1, 'く': 1, 'け': 1, 'こ': 1,
            'が': 1, 'ぎ': 1, 'ぐ': 1, 'げ': 1, 'ご': 1,
            'さ': 1, 'し': 1, 'す': 1, 'せ': 1, 'そ': 1,
            'ざ': 1, 'じ': 1, 'ず': 1, 'ぜ': 1, 'ぞ': 1,
            'た': 1, 'ち': 1, 'つ': 1, 'て': 1, 'と': 1,
            'だ': 1, 'ぢ': 1, 'づ': 1, 'で': 1, 'ど': 1,
            'な': 1, 'に': 1, 'ぬ': 1, 'ね': 1, 'の': 1,
            'は': 1, 'ひ': 1, 'ふ': 1, 'へ': 1, 'ほ': 1,
            'ば': 1, 'び': 1, 'ぶ': 1, 'べ': 1, 'ぼ': 1,
            'ぱ': 1, 'ぴ': 1, 'ぷ': 1, 'ぺ': 1, 'ぽ': 1,
            'ま': 1, 'み': 1, 'む': 1, 'め': 1, 'も': 1,
            'や': 1, 'ゆ': 1, 'よ': 1,
            'ら': 1, 'り': 1, 'る': 1, 'れ': 1, 'ろ': 1,
            'わ': 1, 'ゐ': 1, 'ゑ': 1, 'を': 1, 'ん': 1,
            # 長音・拗音
            'ー': 1, 'っ': 1,
            # 拗音
            'ゃ': 0, 'ゅ': 0, 'ょ': 0,
            'ぁ': 0, 'ぃ': 0, 'ぅ': 0, 'ぇ': 0, 'ぉ': 0,
        }

        # カタカナモーラマップ
        self.katakana_mora = {
            'ア': 1, 'イ': 1, 'ウ': 1, 'エ': 1, 'オ': 1,
            'カ': 1, 'キ': 1, 'ク': 1, 'ケ': 1, 'コ': 1,
            'ガ': 1, 'ギ': 1, 'グ': 1, 'ゲ': 1, 'ゴ': 1,
            'サ': 1, 'シ': 1, 'ス': 1, 'セ': 1, 'ソ': 1,
            'ザ': 1, 'ジ': 1, 'ズ': 1, 'ゼ': 1, 'ゾ': 1,
            'タ': 1, 'チ': 1, 'ツ': 1, 'テ': 1, 'ト': 1,
            'ダ': 1, 'ヂ': 1, 'ヅ': 1, 'デ': 1, 'ド': 1,
            'ナ': 1, 'ニ': 1, 'ヌ': 1, 'ネ': 1, 'ノ': 1,
            'ハ': 1, 'ヒ': 1, 'フ': 1, 'ヘ': 1, 'ホ': 1,
            'バ': 1, 'ビ': 1, 'ブ': 1, 'ベ': 1, 'ボ': 1,
            'パ': 1, 'ピ': 1, 'プ': 1, 'ペ': 1, 'ポ': 1,
            'マ': 1, 'ミ': 1, 'ム': 1, 'メ': 1, 'モ': 1,
            'ヤ': 1, 'ユ': 1, 'ヨ': 1,
            'ラ': 1, 'リ': 1, 'ル': 1, 'レ': 1, 'ロ': 1,
            'ワ': 1, 'ヰ': 1, 'ヱ': 1, 'ヲ': 1, 'ン': 1,
            # 長音・拗音
            'ー': 1, 'ッ': 1,
            # 拗音
            'ャ': 0, 'ュ': 0, 'ョ': 0,
            'ァ': 0, 'ィ': 0, 'ゥ': 0, 'ェ': 0, 'ォ': 0,
        }

    def extract_reading(self, text: str) -> str:
        """テキストから読みを抽出"""
        try:
            result = self.tagger.parse(text)
            readings = []

            for line in result.split('\n'):
                if line == 'EOS' or line == '':
                    break

                parts = line.split('\t')
                if len(parts) >= 2:
                    features = parts[1].split(',')
                    if len(features) >= 8:
                        # 読み情報を取得（8番目の要素）
                        reading = features[7]
                        if reading != '*':
                            readings.append(reading)
                        else:
                            # 読みがない場合は表層形を使用
                            readings.append(parts[0])

            return ''.join(readings)

        except Exception as e:
            logger.error(f"読み抽出エラー: {str(e)}")
            return text

    def count_mora(self, text: str) -> int:
        """モーラ数をカウント"""
        # まずひらがな・カタカナ読みに変換
        reading = self.extract_reading(text)

        # ひらがなに変換
        hiragana = self._to_hiragana(reading)

        # モーラ数カウント
        mora_count = 0
        for char in hiragana:
            if char in self.hiragana_mora:
                mora_count += self.hiragana_mora[char]
            elif char in self.katakana_mora:
                mora_count += self.katakana_mora[char]

        return mora_count

    def _to_hiragana(self, text: str) -> str:
        """カタカナをひらがなに変換"""
        result = ""
        for char in text:
            # カタカナの場合はひらがなに変換
            if 'ァ' <= char <= 'ヶ':
                result += chr(ord(char) - ord('ァ') + ord('ぁ'))
            else:
                result += char
        return result

    def validate_575_structure(self, text: str) -> Tuple[bool, Tuple[int, int, int]]:
        """5-7-5構造の検証"""
        # 改行で分割
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        if len(lines) != 3:
            return False, (0, 0, 0)

        mora_counts = []
        for line in lines:
            count = self.count_mora(line)
            mora_counts.append(count)

        # 5-7-5の検証
        target_pattern = [5, 7, 5]
        is_valid = mora_counts == target_pattern

        return is_valid, tuple(mora_counts)

    def analyze_tsukiuta(self, text: str) -> Dict[str, Any]:
        """月歌の総合分析"""
        # 5-7-5構造の検証
        is_valid, mora_counts = self.validate_575_structure(text)

        # 各行の詳細分析
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        line_analysis = []

        for i, line in enumerate(lines):
            analysis = {
                'line_number': i + 1,
                'text': line,
                'reading': self.extract_reading(line),
                'mora_count': self.count_mora(line),
                'target_mora': [5, 7, 5][i] if i < 3 else 0
            }
            line_analysis.append(analysis)

        return {
            'text': text,
            'is_valid_575': is_valid,
            'mora_counts': mora_counts,
            'total_lines': len(lines),
            'line_analysis': line_analysis,
            'total_mora': sum(mora_counts)
        }

    def suggest_corrections(self, text: str) -> List[str]:
        """5-7-5修正案の提案"""
        analysis = self.analyze_tsukiuta(text)
        suggestions = []

        if analysis['is_valid_575']:
            return ["修正の必要はありません。"]

        for i, line_info in enumerate(analysis['line_analysis']):
            target = [5, 7, 5][i] if i < 3 else 0
            actual = line_info['mora_count']

            if actual != target:
                if actual > target:
                    suggestions.append(f"第{i+1}句: {actual}モーラ → {target}モーラに短縮が必要")
                else:
                    suggestions.append(f"第{i+1}句: {actual}モーラ → {target}モーラに延長が必要")

        return suggestions

def validate_seasonal_words(text: str) -> Dict[str, Any]:
    """季語の検証"""
    # 基本的な季語リスト（拡張可能）
    seasonal_words = {
        '春': ['桜', '花', '春', '新緑', '若葉', 'つばめ', '菜の花'],
        '夏': ['夏', '海', '蝉', '花火', '祭り', '青葉', '涼風'],
        '秋': ['秋', '月', '紅葉', 'もみじ', '虫', '風', '夕暮れ'],
        '冬': ['冬', '雪', '霜', '氷', '寒', '北風', '椿']
    }

    found_words = []
    seasons = []

    for season, words in seasonal_words.items():
        for word in words:
            if word in text:
                found_words.append(word)
                if season not in seasons:
                    seasons.append(season)

    return {
        'seasonal_words': found_words,
        'detected_seasons': seasons,
        'has_seasonal_words': len(found_words) > 0
    }

if __name__ == "__main__":
    # テスト実行
    try:
        counter = MeCabMoraCounter()
        print("✅ MeCabMoraCounter初期化成功")

        # テスト用月歌
        test_tsukiuta = """秋月の
光さやかに
夜を照らす"""

        print(f"\nテスト月歌:\n{test_tsukiuta}")

        # 分析実行
        analysis = counter.analyze_tsukiuta(test_tsukiuta)
        print(f"\n分析結果:")
        print(f"5-7-5適合: {analysis['is_valid_575']}")
        print(f"モーラ数: {analysis['mora_counts']}")

        for line_info in analysis['line_analysis']:
            print(f"第{line_info['line_number']}句: {line_info['text']} ({line_info['mora_count']}モーラ)")

        # 季語検証
        seasonal_analysis = validate_seasonal_words(test_tsukiuta)
        print(f"\n季語分析:")
        print(f"季語: {seasonal_analysis['seasonal_words']}")
        print(f"季節: {seasonal_analysis['detected_seasons']}")

    except Exception as e:
        print(f"❌ エラー: {str(e)}")