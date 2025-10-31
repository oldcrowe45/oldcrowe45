import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """アプリケーション設定"""

    # Flask設定
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    HOST = os.getenv('HOST', '127.0.0.1')
    PORT = int(os.getenv('PORT', 5000))

    # ディレクトリ設定
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    KNOWLEDGE_DIR = os.path.join(BASE_DIR, 'knowledge')
    VECTORSTORE_DIR = os.path.join(BASE_DIR, 'vectorstore')

    # LLM設定
    LLM_PROVIDERS = {
        'openai': {
            'api_key': os.getenv('OPENAI_API_KEY'),
            'models': ['gpt-4-turbo-preview', 'gpt-4', 'gpt-3.5-turbo'],
            'default_model': 'gpt-4-turbo-preview'
        },
        'anthropic': {
            'api_key': os.getenv('ANTHROPIC_API_KEY'),
            'models': ['claude-3-opus-20240229', 'claude-3-sonnet-20240229', 'claude-3-haiku-20240307'],
            'default_model': 'claude-3-sonnet-20240229'
        },
        'ollama': {
            'base_url': os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434'),
            'models': ['llama2', 'mistral', 'mixtral', 'neural-chat'],
            'default_model': 'llama2'
        },
        'local': {
            'model_path': os.getenv('LOCAL_MODEL_PATH'),
            'models': ['custom'],
            'default_model': 'custom'
        }
    }

    # デフォルトLLM設定
    DEFAULT_LLM_PROVIDER = os.getenv('DEFAULT_LLM_PROVIDER', 'openai')
    DEFAULT_TEMPERATURE = float(os.getenv('DEFAULT_TEMPERATURE', 0.7))
    DEFAULT_MAX_TOKENS = int(os.getenv('DEFAULT_MAX_TOKENS', 2000))

    # RAG設定
    EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
    CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', 1000))
    CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', 200))
    TOP_K_RESULTS = int(os.getenv('TOP_K_RESULTS', 4))

    # Web検索設定
    ENABLE_WEB_SEARCH = os.getenv('ENABLE_WEB_SEARCH', 'True').lower() == 'true'
    MAX_SEARCH_RESULTS = int(os.getenv('MAX_SEARCH_RESULTS', 5))

    # システムプロンプト
    DEFAULT_SYSTEM_PROMPT = """あなたは親切で知識豊富なAIアシスタントです。
与えられた情報に基づいて、正確で分かりやすい回答を提供してください。
情報源が不明確な場合は、その旨を伝えてください。"""

    # サポートされるファイル形式
    SUPPORTED_FILE_TYPES = ['.txt', '.pdf', '.docx', '.md', '.html', '.json']

    @classmethod
    def get_llm_config(cls, provider=None):
        """指定されたプロバイダーのLLM設定を取得"""
        if provider is None:
            provider = cls.DEFAULT_LLM_PROVIDER
        return cls.LLM_PROVIDERS.get(provider, {})

    @classmethod
    def validate_config(cls):
        """設定の妥当性を検証"""
        warnings = []

        # APIキーの確認
        for provider, config in cls.LLM_PROVIDERS.items():
            if provider in ['openai', 'anthropic']:
                if not config.get('api_key'):
                    warnings.append(f"{provider.upper()}_API_KEY が設定されていません")

        # ディレクトリの存在確認
        for directory in [cls.KNOWLEDGE_DIR, cls.VECTORSTORE_DIR]:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)

        return warnings
