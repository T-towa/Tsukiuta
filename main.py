#!/usr/bin/env python3
"""Tsukiuta プロジェクト メイン CLI インターフェース"""
import os
import sys
import logging
import typer
from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from pathlib import Path
from dotenv import load_dotenv

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.dataset_generator import TsukiutaDatasetGenerator
from src.utils.vertex_client import VertexAIClient
from src.utils.mecab_utils import MeCabMoraCounter, validate_seasonal_words

load_dotenv()

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = typer.Typer(help="🌙 Tsukiuta AI-powered 5-7-5 月歌生成システム")
console = Console()

@app.command()
def setup():
    """環境セットアップ確認"""
    console.print("[bold blue]🌙 Tsukiuta 環境セットアップ確認[/bold blue]")
    console.print("=" * 50)

    success = True

    try:
        # Vertex AI接続テスト
        console.print("[yellow]Vertex AI接続テスト中...[/yellow]")
        client = VertexAIClient()
        if client.test_connection():
            console.print("✅ Vertex AI接続成功")
        else:
            console.print("❌ Vertex AI接続失敗")
            success = False

    except Exception as e:
        console.print(f"❌ Vertex AI エラー: {str(e)}")
        success = False

    try:
        # MeCab動作テスト
        console.print("[yellow]MeCab動作テスト中...[/yellow]")
        mecab = MeCabMoraCounter()
        test_result = mecab.count_mora("月歌生成テスト")
        console.print(f"✅ MeCab動作確認: {test_result}モーラ")

    except Exception as e:
        console.print(f"❌ MeCab エラー: {str(e)}")
        success = False

    # ディレクトリ構造確認
    required_dirs = ['src', 'data/raw', 'data/processed', 'data/annotated', 'models', 'logs']
    console.print("[yellow]ディレクトリ構造確認中...[/yellow]")

    for dir_path in required_dirs:
        full_path = Path(dir_path)
        if full_path.exists():
            console.print(f"✅ {dir_path}/")
        else:
            console.print(f"❌ {dir_path}/ (作成中...)")
            full_path.mkdir(parents=True, exist_ok=True)
            console.print(f"✅ {dir_path}/ 作成完了")

    console.print("\n" + "=" * 50)
    if success:
        console.print("[bold green]🎉 セットアップ完了！[/bold green]")
        console.print("次のコマンド: [bold]python main.py generate-data --num-samples 10[/bold]")
    else:
        console.print("[bold red]❌ セットアップに問題があります[/bold red]")

@app.command()
def generate_data(
    num_samples: int = typer.Option(10, "--num-samples", "-n", help="生成するサンプル数"),
    dataset_type: str = typer.Option("basic", "--type", "-t", help="データセットタイプ (basic/diverse)"),
    save_to_db: bool = typer.Option(True, "--save", help="データベースに保存"),
    export_json: bool = typer.Option(False, "--json", help="JSONファイルにエクスポート")
):
    """月歌データセットを生成"""
    console.print(f"[bold blue]🌙 月歌データセット生成開始[/bold blue]")
    console.print(f"タイプ: {dataset_type}, サンプル数: {num_samples}")

    try:
        generator = TsukiutaDatasetGenerator()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("データ生成中...", total=None)

            # データセット生成
            if dataset_type == "basic":
                samples = generator.generate_basic_dataset(num_samples)
            elif dataset_type == "diverse":
                samples = generator.generate_diverse_dataset(num_samples)
            else:
                raise ValueError(f"不明なデータセットタイプ: {dataset_type}")

            progress.update(task, description="MeCab分析中...")

            # MeCab分析を追加
            mecab = MeCabMoraCounter()
            for sample in samples:
                is_valid, mora_counts = mecab.validate_575_structure(sample.text)
                sample.mora_count = mora_counts
                sample.is_valid_575 = is_valid

            progress.update(task, description="保存中...")

            # データベース保存
            if save_to_db:
                generator.save_samples(samples, dataset_type)

            # JSON エクスポート
            if export_json:
                json_file = generator.export_to_json(dataset_type)
                console.print(f"📄 JSONエクスポート: {json_file}")

        # 結果表示
        console.print(f"\n[bold green]✅ 生成完了: {len(samples)}サンプル[/bold green]")

        # 統計表示
        valid_count = sum(1 for s in samples if s.is_valid_575)
        console.print(f"5-7-5適合率: {valid_count}/{len(samples)} ({valid_count/len(samples)*100:.1f}%)")

        # サンプル表示
        if samples:
            console.print("\n[bold]📝 生成サンプル例:[/bold]")
            for i, sample in enumerate(samples[:3]):
                panel_content = f"""テーマ: {sample.theme}
スタイル: {sample.style}
月歌:
{sample.text}

印象: {sample.impression}
モーラ数: {sample.mora_count}
5-7-5適合: {"✅" if sample.is_valid_575 else "❌"}"""

                console.print(Panel(
                    panel_content,
                    title=f"サンプル {i+1}",
                    border_style="blue"
                ))

    except Exception as e:
        console.print(f"[bold red]❌ データ生成エラー: {str(e)}[/bold red]")
        raise typer.Exit(1)

@app.command()
def analyze_text(
    text: str = typer.Argument(..., help="分析する月歌テキスト"),
    show_details: bool = typer.Option(False, "--details", "-d", help="詳細分析を表示")
):
    """月歌テキストを分析"""
    console.print("[bold blue]🔍 月歌分析[/bold blue]")

    try:
        mecab = MeCabMoraCounter()

        # 基本分析
        analysis = mecab.analyze_tsukiuta(text)

        # 結果表示
        console.print(f"\n[bold]📝 入力テキスト:[/bold]")
        console.print(Panel(text, border_style="blue"))

        console.print(f"\n[bold]📊 分析結果:[/bold]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("項目")
        table.add_column("結果")

        table.add_row("5-7-5適合", "✅" if analysis['is_valid_575'] else "❌")
        table.add_row("モーラ数", str(analysis['mora_counts']))
        table.add_row("総行数", str(analysis['total_lines']))
        table.add_row("総モーラ数", str(analysis['total_mora']))

        console.print(table)

        # 詳細分析
        if show_details:
            console.print(f"\n[bold]📋 行別詳細:[/bold]")
            detail_table = Table(show_header=True, header_style="bold cyan")
            detail_table.add_column("行")
            detail_table.add_column("テキスト")
            detail_table.add_column("読み")
            detail_table.add_column("モーラ数")
            detail_table.add_column("目標")
            detail_table.add_column("適合")

            for line_info in analysis['line_analysis']:
                target = [5, 7, 5][line_info['line_number']-1] if line_info['line_number'] <= 3 else 0
                is_match = line_info['mora_count'] == target

                detail_table.add_row(
                    str(line_info['line_number']),
                    line_info['text'],
                    line_info['reading'],
                    str(line_info['mora_count']),
                    str(target),
                    "✅" if is_match else "❌"
                )

            console.print(detail_table)

        # 修正提案
        if not analysis['is_valid_575']:
            suggestions = mecab.suggest_corrections(text)
            console.print(f"\n[bold yellow]💡 修正提案:[/bold yellow]")
            for suggestion in suggestions:
                console.print(f"• {suggestion}")

        # 季語分析
        seasonal_analysis = validate_seasonal_words(text)
        if seasonal_analysis['has_seasonal_words']:
            console.print(f"\n[bold green]🍃 季語分析:[/bold green]")
            console.print(f"検出された季語: {', '.join(seasonal_analysis['seasonal_words'])}")
            console.print(f"季節: {', '.join(seasonal_analysis['detected_seasons'])}")

    except Exception as e:
        console.print(f"[bold red]❌ 分析エラー: {str(e)}[/bold red]")
        raise typer.Exit(1)

@app.command()
def generate_single(
    theme: str = typer.Option("月明かり", "--theme", "-t", help="テーマ"),
    style: str = typer.Option("伝統的", "--style", "-s", help="スタイル"),
    analyze: bool = typer.Option(True, "--analyze", "-a", help="生成後に分析")
):
    """単体月歌を生成"""
    console.print("[bold blue]🌙 単体月歌生成[/bold blue]")

    try:
        client = VertexAIClient()

        prompt = f"""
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
"""

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("月歌生成中...", total=None)

            tsukiuta = client.generate_text(prompt)

        console.print(f"\n[bold green]✅ 月歌生成完了[/bold green]")
        console.print(f"テーマ: {theme}, スタイル: {style}")

        console.print(Panel(tsukiuta.strip(), title="生成された月歌", border_style="green"))

        # 分析実行
        if analyze:
            console.print("\n" + "="*50)
            # analyze_textコマンドの機能を呼び出し
            from typer.testing import CliRunner
            runner = CliRunner()
            result = runner.invoke(app, ["analyze-text", tsukiuta.strip(), "--details"])

    except Exception as e:
        console.print(f"[bold red]❌ 生成エラー: {str(e)}[/bold red]")
        raise typer.Exit(1)

@app.command()
def stats():
    """データセット統計情報を表示"""
    console.print("[bold blue]📊 データセット統計[/bold blue]")

    try:
        generator = TsukiutaDatasetGenerator()
        stats = generator.get_stats()

        # 全体統計
        console.print(f"\n[bold]📈 全体統計:[/bold]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("項目")
        table.add_column("値")

        table.add_row("総サンプル数", str(stats['total_samples']))
        table.add_row("5-7-5適合率", f"{stats['valid_575_rate']*100:.1f}%")

        console.print(table)

        # データセットタイプ別
        if stats['by_dataset_type']:
            console.print(f"\n[bold]📋 データセットタイプ別:[/bold]")
            type_table = Table(show_header=True, header_style="bold cyan")
            type_table.add_column("タイプ")
            type_table.add_column("サンプル数")

            for dtype, count in stats['by_dataset_type'].items():
                type_table.add_row(dtype, str(count))

            console.print(type_table)

        # テーマ別
        if stats['by_theme']:
            console.print(f"\n[bold]🎨 テーマ別:[/bold]")
            theme_table = Table(show_header=True, header_style="bold green")
            theme_table.add_column("テーマ")
            theme_table.add_column("サンプル数")

            for theme, count in stats['by_theme'].items():
                theme_table.add_row(theme, str(count))

            console.print(theme_table)

        # スタイル別
        if stats['by_style']:
            console.print(f"\n[bold]✨ スタイル別:[/bold]")
            style_table = Table(show_header=True, header_style="bold yellow")
            style_table.add_column("スタイル")
            style_table.add_column("サンプル数")

            for style, count in stats['by_style'].items():
                style_table.add_row(style, str(count))

            console.print(style_table)

    except Exception as e:
        console.print(f"[bold red]❌ 統計取得エラー: {str(e)}[/bold red]")
        raise typer.Exit(1)

if __name__ == "__main__":
    app()