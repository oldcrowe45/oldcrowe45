import os
from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename
import uuid

from config import Config
from models.rag_system import RAGSystem
from models.llm_manager import LLMManager


app = Flask(__name__)
app.config.from_object(Config)

# RAGシステムの初期化
rag_system = RAGSystem()
llm_manager = LLMManager()

# セッションごとの設定を保存
session_configs = {}


@app.route('/')
def index():
    """メインページ"""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """現在の設定を取得"""
    session_id = request.args.get('session_id')

    if session_id and session_id in session_configs:
        config = session_configs[session_id]
    else:
        config = {
            'mode': 'closed',
            'llm_provider': app.config['DEFAULT_LLM_PROVIDER'],
            'llm_model': None,
            'system_prompt': app.config['DEFAULT_SYSTEM_PROMPT'],
            'temperature': app.config['DEFAULT_TEMPERATURE'],
        }

    # 利用可能なモデル一覧を追加
    available_models = llm_manager.list_available_models()

    return jsonify({
        'config': config,
        'available_models': available_models
    })


@app.route('/api/config', methods=['POST'])
def update_config():
    """設定を更新"""
    data = request.json
    session_id = data.get('session_id')

    if not session_id:
        session_id = str(uuid.uuid4())

    # 設定を更新
    if session_id not in session_configs:
        session_configs[session_id] = {
            'mode': 'closed',
            'llm_provider': app.config['DEFAULT_LLM_PROVIDER'],
            'llm_model': None,
            'system_prompt': app.config['DEFAULT_SYSTEM_PROMPT'],
            'temperature': app.config['DEFAULT_TEMPERATURE'],
        }

    # 更新するフィールド
    if 'mode' in data:
        session_configs[session_id]['mode'] = data['mode']
    if 'llm_provider' in data:
        session_configs[session_id]['llm_provider'] = data['llm_provider']
    if 'llm_model' in data:
        session_configs[session_id]['llm_model'] = data['llm_model']
    if 'system_prompt' in data:
        session_configs[session_id]['system_prompt'] = data['system_prompt']
    if 'temperature' in data:
        session_configs[session_id]['temperature'] = float(data['temperature'])

    return jsonify({
        'session_id': session_id,
        'config': session_configs[session_id]
    })


@app.route('/api/chat', methods=['POST'])
def chat():
    """チャット API"""
    data = request.json
    question = data.get('question')
    session_id = data.get('session_id')

    if not question:
        return jsonify({'error': '質問が空です'}), 400

    # セッション設定の取得
    config = session_configs.get(session_id, {
        'mode': 'closed',
        'llm_provider': app.config['DEFAULT_LLM_PROVIDER'],
        'llm_model': None,
        'system_prompt': app.config['DEFAULT_SYSTEM_PROMPT'],
        'temperature': app.config['DEFAULT_TEMPERATURE'],
    })

    try:
        # RAGシステムで質問に回答
        result = rag_system.query(
            question=question,
            mode=config['mode'],
            system_prompt=config['system_prompt'],
            llm_provider=config['llm_provider'],
            llm_model=config['llm_model'],
            temperature=config['temperature']
        )

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload', methods=['POST'])
def upload_files():
    """ファイルアップロード API"""
    if 'files' not in request.files:
        return jsonify({'error': 'ファイルが選択されていません'}), 400

    files = request.files.getlist('files')
    uploaded_files = []

    # ファイルを保存
    for file in files:
        if file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['KNOWLEDGE_DIR'], filename)
            file.save(filepath)
            uploaded_files.append(filepath)

    # RAGシステムに追加
    try:
        result = rag_system.add_documents_from_files(uploaded_files)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/knowledge/text', methods=['POST'])
def add_text_knowledge():
    """テキストナレッジを追加 API"""
    data = request.json
    text = data.get('text')
    title = data.get('title', 'Untitled')

    if not text:
        return jsonify({'error': 'テキストが空です'}), 400

    try:
        metadata = {'source': 'manual_input', 'title': title}
        success = rag_system.add_text_knowledge(text, metadata)

        if success:
            return jsonify({'success': True, 'message': 'ナレッジを追加しました'})
        else:
            return jsonify({'error': 'ナレッジの追加に失敗しました'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/knowledge/clear', methods=['POST'])
def clear_knowledge():
    """ナレッジベースをクリア API"""
    try:
        success = rag_system.clear_vectorstore()

        if success:
            return jsonify({'success': True, 'message': 'ナレッジベースをクリアしました'})
        else:
            return jsonify({'error': 'クリアに失敗しました'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """統計情報を取得 API"""
    try:
        stats = rag_system.get_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """ヘルスチェック"""
    return jsonify({'status': 'ok'})


@app.route('/api/api-keys', methods=['GET'])
def get_api_keys():
    """APIキーの取得（マスク済み）"""
    env_file = os.path.join(Config.BASE_DIR, '.env')
    api_keys = {
        'openai_api_key': '',
        'anthropic_api_key': '',
        'has_openai': False,
        'has_anthropic': False
    }

    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key == 'OPENAI_API_KEY':
                        api_keys['has_openai'] = bool(value)
                        api_keys['openai_api_key'] = mask_api_key(value)
                    elif key == 'ANTHROPIC_API_KEY':
                        api_keys['has_anthropic'] = bool(value)
                        api_keys['anthropic_api_key'] = mask_api_key(value)

    return jsonify(api_keys)


@app.route('/api/api-keys', methods=['POST'])
def update_api_keys():
    """APIキーの更新"""
    data = request.json
    env_file = os.path.join(Config.BASE_DIR, '.env')

    # 既存の.envファイルを読み込む
    env_vars = {}
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    env_vars[key] = value

    # 新しいAPIキーを更新
    if 'openai_api_key' in data:
        openai_key = data['openai_api_key'].strip()
        # マスクされたキー（*を含む）の場合は既存のキーを維持
        if openai_key and '*' not in openai_key:
            env_vars['OPENAI_API_KEY'] = openai_key
        elif not openai_key:
            # 空の場合は削除
            env_vars.pop('OPENAI_API_KEY', None)
        # マスクされている場合は既存の値を維持（何もしない）

    if 'anthropic_api_key' in data:
        anthropic_key = data['anthropic_api_key'].strip()
        # マスクされたキー（*を含む）の場合は既存のキーを維持
        if anthropic_key and '*' not in anthropic_key:
            env_vars['ANTHROPIC_API_KEY'] = anthropic_key
        elif not anthropic_key:
            # 空の場合は削除
            env_vars.pop('ANTHROPIC_API_KEY', None)
        # マスクされている場合は既存の値を維持（何もしない）

    # .envファイルに書き込む
    try:
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write("# LLM API Keys\n")
            f.write("# OpenAIを使用する場合（必須）\n")
            f.write(f"OPENAI_API_KEY={env_vars.get('OPENAI_API_KEY', '')}\n")
            f.write("\n# Anthropic (Claude)を使用する場合（必須）\n")
            f.write(f"ANTHROPIC_API_KEY={env_vars.get('ANTHROPIC_API_KEY', '')}\n")
            f.write("\n# デフォルトのLLMプロバイダー\n")
            f.write(f"DEFAULT_LLM_PROVIDER={env_vars.get('DEFAULT_LLM_PROVIDER', 'openai')}\n")
            f.write("\n# LLM設定\n")
            f.write(f"DEFAULT_TEMPERATURE={env_vars.get('DEFAULT_TEMPERATURE', '0.7')}\n")
            f.write(f"DEFAULT_MAX_TOKENS={env_vars.get('DEFAULT_MAX_TOKENS', '2000')}\n")

        # 環境変数を再読み込み
        from dotenv import load_dotenv
        load_dotenv(override=True)

        # LLM設定も更新
        Config.LLM_PROVIDERS['openai']['api_key'] = env_vars.get('OPENAI_API_KEY')
        Config.LLM_PROVIDERS['anthropic']['api_key'] = env_vars.get('ANTHROPIC_API_KEY')

        return jsonify({'success': True, 'message': 'APIキーを更新しました'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def mask_api_key(api_key):
    """APIキーをマスクする（セキュリティのため）"""
    if not api_key:
        return ''
    if len(api_key) <= 8:
        return '*' * len(api_key)
    return api_key[:4] + '*' * (len(api_key) - 8) + api_key[-4:]


def create_app():
    """アプリケーション作成"""
    # 設定の検証
    warnings = Config.validate_config()
    if warnings:
        print("[警告] 設定の警告:")
        for warning in warnings:
            print(f"  - {warning}")

    return app


if __name__ == '__main__':
    app = create_app()
    print(f"[起動] NotebookLM RAG Chat アプリケーションを起動します...")
    print(f"[URL] http://{app.config['HOST']}:{app.config['PORT']}")
    print(f"[情報] Ctrl+C で終了します")

    app.run(
        host=app.config['HOST'],
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )
