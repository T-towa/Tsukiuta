#!/usr/bin/env python3
"""環境構築確認スクリプト"""
import sys
import os
import importlib

def check_all():
    """全項目チェック実行"""
    checks = [
        ('Python Version', check_python),
        ('Core Packages', check_packages),
        ('MeCab', check_mecab),
        ('Environment', check_environment),
        ('Project Structure', check_structure)
    ]

    print("🌙 Tsukiuta 環境チェック")
    print("=" * 40)

    all_passed = True
    for name, func in checks:
        print(f"\n[{name}]")
        result = func()
        if not result:
            all_passed = False

    print("\n" + "=" * 40)
    if all_passed:
        print("🎉 すべてのチェックに合格しました！")
        print("次のステップ: python main.py generate-data --num-samples 10")
    else:
        print("❌ いくつかの項目で問題があります")
        print("setup_environment.shを再実行してください")

def check_python():
    """Pythonバージョンチェック"""
    v = sys.version_info
    if v.major >= 3 and v.minor >= 9:
        print(f"✅ Python {v.major}.{v.minor}.{v.micro}")
        return True
    else:
        print(f"❌ Python 3.9+ required (current: {v.major}.{v.minor})")
        return False

def check_packages():
    """重要パッケージのチェック"""
    essential_packages = [
        'torch', 'transformers', 'MeCab',
        'streamlit', 'pandas', 'google.cloud.aiplatform'
    ]

    all_ok = True
    for pkg in essential_packages:
        try:
            m = importlib.import_module(pkg)
            version = getattr(m, '__version__', 'installed')
            print(f"✅ {pkg}: {version}")
        except ImportError:
            print(f"❌ {pkg}: Not installed")
            all_ok = False
    return all_ok

def check_mecab():
    """MeCab動作チェック"""
    try:
        import MeCab
        mecab = MeCab.Tagger()
        result = mecab.parse("月歌生成テスト")
        if "月" in result and "歌" in result:
            print("✅ MeCab: Working properly")
            return True
        else:
            print("⚠️ MeCab: Parse result unusual")
            return False
    except Exception as e:
        print(f"❌ MeCab: {str(e)}")
        return False

def check_environment():
    """環境変数・設定ファイルチェック"""
    from dotenv import load_dotenv
    load_dotenv()

    all_ok = True

    if os.path.exists('.env'):
        print("✅ .env file exists")
    else:
        print("⚠️ .env file not found (using defaults)")

    gcp_project = os.getenv('GCP_PROJECT_ID')
    if gcp_project:
        print(f"✅ GCP_PROJECT_ID set: {gcp_project}")
    else:
        print("⚠️ GCP_PROJECT_ID not set")
        all_ok = False

    return all_ok

def check_structure():
    """プロジェクト構造チェック"""
    required_dirs = [
        'src', 'data/raw', 'data/processed', 'data/annotated',
        'models', 'annotation_app', 'logs'
    ]

    all_ok = True
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"✅ {dir_path}/")
        else:
            print(f"❌ {dir_path}/ missing")
            all_ok = False

    return all_ok

if __name__ == "__main__":
    check_all()