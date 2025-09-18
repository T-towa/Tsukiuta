# 03. 評価アプリケーション

## 🎯 評価システム概要

### 目的
- 生成された月歌の品質を人間が評価
- RLHFのための訓練データ収集
- 評価者間の一致率を確保

### 評価モード
1. **個別評価**: 5つの基準で0-10点評価
2. **ペア比較**: A/B形式で優劣判定
3. **一括評価**: 効率的な大量評価

## 🚀 アプリケーション起動

### 基本的な起動

```bash
# Streamlitアプリ起動
streamlit run annotation_app/app.py

# ポート指定
streamlit run annotation_app/app.py --server.port 8501

# 外部アクセス許可
streamlit run annotation_app/app.py --server.address 0.0.0.0
```

### スクリプトから起動

```python
# main.py から
python main.py annotation-app
```

## 💻 アプリケーション実装

### メインアプリケーション

```python
# annotation_app/app.py
import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import json
from pathlib import Path

class TsukiutaEvaluationApp:
    def __init__(self):
        # データベース初期化
        self.init_database()
        
        # セッション管理
        self.init_session_state()
        
        # 評価基準の重み
        self.weights = {
            'format_575': 0.30,
            'relevance': 0.25,
            'creativity': 0.20,
            'naturalness': 0.15,
            'atmosphere': 0.10
        }
    
    def run(self):
        """メインアプリ実行"""
        st.set_page_config(
            page_title="月歌評価システム",
            page_icon="🌙",
            layout="wide"
        )
        
        # ログインチェック
        if not st.session_state.get('evaluator_id'):
            self.render_login()
            return
        
        # サイドバー
        with st.sidebar:
            self.render_sidebar()
        
        # メインコンテンツ
        mode = st.session_state.get('mode', 'dashboard')
        
        if mode == 'dashboard':
            self.render_dashboard()
        elif mode == 'individual':
            self.render_individual_evaluation()
        elif mode == 'comparison':
            self.render_comparison_evaluation()
        elif mode == 'batch':
            self.render_batch_evaluation()
```

### 個別評価モード

```python
def render_individual_evaluation(self):
    """個別評価インターフェース"""
    st.header("📝 個別評価モード")
    
    # サンプル読み込み
    sample = self.load_next_sample()
    
    if not sample:
        st.warning("評価するデータがありません")
        return
    
    # 進捗表示
    progress = st.progress(
        self.current_index / self.total_samples
    )
    st.write(f"進捗: {self.current_index}/{self.total_samples}")
    
    # 2カラムレイアウト
    col1, col2 = st.columns([3, 2])
    
    with col1:
        # 感想と月歌表示
        st.info(f"**感想:** {sample['impression']}")
        st.success(f"**月歌:** {sample['tsukiuta']}")
        
        # 5-7-5分解表示
        parts = sample['tsukiuta'].split()
        if len(parts) == 3:
            st.caption(
                f"上の句: {parts[0]} | "
                f"中の句: {parts[1]} | "
                f"下の句: {parts[2]}"
            )
    
    with col2:
        # 評価スライダー
        scores = {}
        
        scores['format_575'] = st.slider(
            "5-7-5形式の遵守",
            0, 10, 5,
            help="正確に5-7-5になっているか"
        )
        
        scores['relevance'] = st.slider(
            "感想との関連性",
            0, 10, 5,
            help="感想の内容が反映されているか"
        )
        
        scores['creativity'] = st.slider(
            "創造性・独自性",
            0, 10, 5,
            help="独創的で面白い表現か"
        )
        
        scores['naturalness'] = st.slider(
            "日本語の自然さ",
            0, 10, 5,
            help="文法的に正しく読みやすいか"
        )
        
        scores['atmosphere'] = st.slider(
            "会場雰囲気との適合",
            0, 10, 5,
            help="月見光路の雰囲気に合っているか"
        )
        
        # 総合スコア計算
        total = sum(
            scores[k] * self.weights[k] 
            for k in scores
        )
        st.metric("総合スコア", f"{total:.1f}")
        
        # コメント
        comment = st.text_area("コメント（任意）")
    
    # 送信ボタン
    if st.button("評価を送信", type="primary"):
        self.save_evaluation(sample, scores, comment)
        st.success("保存しました！")
        self.next_sample()
        st.rerun()
```

### ペア比較モード

```python
def render_comparison_evaluation(self):
    """ペア比較インターフェース"""
    st.header("⚖️ ペア比較モード")
    
    # ペア読み込み
    pair = self.load_comparison_pair()
    
    if not pair:
        st.warning("比較するペアがありません")
        return
    
    # 感想表示
    st.info(f"**感想:** {pair['impression']}")
    
    # 2つの月歌を並べて表示
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("月歌 A")
        st.success(pair['tsukiuta_a'])
        
        # スタイル情報
        if 'style_a' in pair:
            st.caption(f"スタイル: {pair['style_a']}")
    
    with col2:
        st.subheader("月歌 B")
        st.success(pair['tsukiuta_b'])
        
        if 'style_b' in pair:
            st.caption(f"スタイル: {pair['style_b']}")
    
    st.divider()
    
    # 評価セクション
    preference = st.radio(
        "どちらがより良い月歌ですか？",
        ["A", "B", "同等"],
        horizontal=True
    )
    
    # 選択理由
    reasons = st.multiselect(
        "選択理由（複数選択可）",
        [
            "5-7-5が正確",
            "関連性が高い",
            "より創造的",
            "自然な日本語",
            "雰囲気が良い"
        ]
    )
    
    comment = st.text_area("詳細コメント（任意）")
    
    # 送信
    if st.button("評価を送信", type="primary"):
        self.save_comparison(
            pair, preference, reasons, comment
        )
        st.success("保存しました！")
        st.rerun()
```

### 一括評価モード（効率化）

```python
def render_batch_evaluation(self):
    """一括評価モード"""
    st.header("⚡ 一括評価モード")
    st.info("10件を素早く評価できます")
    
    # バッチ読み込み
    samples = self.load_batch(size=10)
    
    if not samples:
        st.warning("データがありません")
        return
    
    # 評価結果格納用
    evaluations = []
    
    # アコーディオン形式で表示
    for i, sample in enumerate(samples):
        with st.expander(
            f"#{i+1}: {sample['impression'][:30]}...",
            expanded=(i==0)
        ):
            col1, col2 = st.columns([3, 2])
            
            with col1:
                st.info(f"感想: {sample['impression']}")
                st.success(f"月歌: {sample['tsukiuta']}")
            
            with col2:
                # クイック評価（3段階）
                quality = st.select_slider(
                    "品質",
                    options=["低", "中", "高"],
                    value="中",
                    key=f"quality_{i}"
                )
                
                # 問題点チェック
                issues = st.multiselect(
                    "問題点",
                    ["5-7-5違反", "関連性なし", "不自然"],
                    key=f"issues_{i}"
                )
                
                evaluations.append({
                    'sample': sample,
                    'quality': quality,
                    'issues': issues
                })
    
    # 一括保存
    if st.button("すべて保存", type="primary"):
        for eval_data in evaluations:
            self.save_quick_evaluation(eval_data)
        st.success(f"{len(evaluations)}件保存しました！")
        st.rerun()
```

## 📊 ダッシュボード

```python
def render_dashboard(self):
    """統計ダッシュボード"""
    st.title("📊 評価ダッシュボード")
    
    # メトリクス表示
    col1, col2, col3, col4 = st.columns(4)
    
    stats = self.get_statistics()
    
    with col1:
        st.metric(
            "総評価数",
            stats['total_evaluations'],
            delta=stats['today_evaluations']
        )
    
    with col2:
        st.metric(
            "平均スコア",
            f"{stats['avg_score']:.2f}",
            delta=f"{stats['score_change']:+.1f}"
        )
    
    with col3:
        st.metric(
            "評価者数",
            stats['total_evaluators']
        )
    
    with col4:
        st.metric(
            "完了率",
            f"{stats['completion_rate']:.0%}"
        )
    
    # グラフ表示
    st.subheader("評価推移")
    
    # Plotlyでインタラクティブグラフ
    import plotly.express as px
    
    df_timeline = self.get_timeline_data()
    
    fig = px.line(
        df_timeline,
        x='date',
        y='count',
        title='日別評価数',
        markers=True
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # スコア分布
    col1, col2 = st.columns(2)
    
    with col1:
        df_scores = self.get_score_distribution()
        fig = px.histogram(
            df_scores,
            x='score',
            nbins=20,
            title='スコア分布'
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        df_criteria = self.get_criteria_scores()
        fig = px.bar(
            df_criteria,
            x='criteria',
            y='avg_score',
            title='評価項目別平均スコア'
        )
        st.plotly_chart(fig, use_container_width=True)
```

## 💾 データベース設計

### SQLiteスキーマ

```sql
-- 評価者テーブル
CREATE TABLE evaluators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    email TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 個別評価テーブル
CREATE TABLE evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evaluator_id INTEGER,
    sample_id TEXT,
    impression TEXT,
    tsukiuta TEXT,
    format_575_score INTEGER,
    relevance_score INTEGER,
    creativity_score INTEGER,
    naturalness_score INTEGER,
    atmosphere_score INTEGER,
    total_score REAL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (evaluator_id) REFERENCES evaluators(id)
);

-- ペア比較テーブル
CREATE TABLE comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evaluator_id INTEGER,
    pair_id TEXT,
    impression TEXT,
    tsukiuta_a TEXT,
    tsukiuta_b TEXT,
    preference TEXT CHECK(preference IN ('A', 'B', '同等')),
    reasons TEXT,  -- JSON配列
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (evaluator_id) REFERENCES evaluators(id)
);

-- インデックス
CREATE INDEX idx_evaluations_evaluator ON evaluations(evaluator_id);
CREATE INDEX idx_comparisons_evaluator ON comparisons(evaluator_id);
CREATE INDEX idx_evaluations_created ON evaluations(created_at);
```

## 🎨 UIカスタマイズ

### カスタムCSS

```python
# annotation_app/style.py

def apply_custom_style():
    st.markdown("""
    <style>
    /* メインコンテナ */
    .main {
        padding: 2rem;
    }
    
    /* 月歌表示ボックス */
    .stSuccess {
        font-size: 1.2em;
        font-weight: bold;
        padding: 1rem;
        border-radius: 10px;
    }
    
    /* スライダーラベル */
    .stSlider label {
        font-weight: bold;
        color: #2e7d32;
    }
    
    /* ボタン */
    .stButton > button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
        font-weight: bold;
    }
    
    /* プログレスバー */
    .stProgress > div > div {
        background-color: #4CAF50;
    }
    </style>
    """, unsafe_allow_html=True)
```

## ⚡ 効率化機能

### キーボードショートカット

```javascript
// annotation_app/static/shortcuts.js
document.addEventListener('keydown', function(e) {
    // 数字キーで評価
    if (e.key >= '0' && e.key <= '9') {
        const score = parseInt(e.key);
        // 現在フォーカスのスライダーに値を設定
        updateCurrentSlider(score);
    }
    
    // Enter で送信
    if (e.key === 'Enter' && e.ctrlKey) {
        submitEvaluation();
    }
    
    // 矢印キーでナビゲーション
    if (e.key === 'ArrowRight') {
        nextSample();
    }
    if (e.key === 'ArrowLeft') {
        previousSample();
    }
});
```

## 📈 評価データ分析

```python
# scripts/analyze_evaluations.py
import pandas as pd
import sqlite3

def analyze_evaluations(db_path: str):
    conn = sqlite3.connect(db_path)
    
    # 評価データ読み込み
    df = pd.read_sql("""
        SELECT * FROM evaluations
        ORDER BY created_at
    """, conn)
    
    # 基本統計
    print("📊 評価統計")
    print(f"総評価数: {len(df)}")
    print(f"平均スコア: {df['total_score'].mean():.2f}")
    print(f"標準偏差: {df['total_score'].std():.2f}")
    
    # 評価者間一致率
    evaluator_scores = df.groupby(['sample_id', 'evaluator_id'])[
        'total_score'
    ].mean().unstack()
    
    correlation = evaluator_scores.corr()
    print(f"\n評価者間相関: {correlation.mean().mean():.3f}")
    
    # 項目別分析
    criteria = [
        'format_575', 'relevance', 'creativity',
        'naturalness', 'atmosphere'
    ]
    
    for criterion in criteria:
        col = f"{criterion}_score"
        print(f"{criterion}: {df[col].mean():.2f}")
```

## 📤 データエクスポート

```python
def export_evaluations(self):
    """評価データのエクスポート"""
    
    # データ取得
    df_eval = pd.read_sql(
        "SELECT * FROM evaluations", 
        self.conn
    )
    df_comp = pd.read_sql(
        "SELECT * FROM comparisons",
        self.conn
    )
    
    # タイムスタンプ
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # CSV出力
    df_eval.to_csv(
        f"data/annotated/evaluations_{timestamp}.csv",
        index=False
    )
    df_comp.to_csv(
        f"data/annotated/comparisons_{timestamp}.csv",
        index=False
    )
    
    # JSON出力（メタデータ付き）
    output = {
        'metadata': {
            'exported_at': timestamp,
            'total_evaluations': len(df_eval),
            'total_comparisons': len(df_comp),
            'evaluators': df_eval['evaluator_id'].nunique()
        },
        'evaluations': df_eval.to_dict('records'),
        'comparisons': df_comp.to_dict('records')
    }
    
    with open(f"data/annotated/export_{timestamp}.json", 'w') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
```

## 📌 次のステップ

評価データ収集が完了したら:

1. **モデル訓練** → [04_model_training.md](./04_model_training.md)
2. **設定確認** → [config_reference.md](./config_reference.md)
3. **API仕様** → [api_reference.md](./api_reference.md)

---
[← データ生成](./02_data_generation.md) | [次へ: モデル訓練 →](./04_model_training.md)