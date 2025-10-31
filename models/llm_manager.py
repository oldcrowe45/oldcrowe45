from typing import Optional, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.llms import Ollama
from langchain_community.llms import LlamaCpp
from langchain_core.language_models import BaseLanguageModel
from config import Config


class LLMManager:
    """複数のLLMプロバイダーを管理するクラス"""

    def __init__(self):
        self.config = Config()
        self._llm_cache: Dict[str, BaseLanguageModel] = {}

    def get_llm(
        self,
        provider: str = None,
        model: str = None,
        temperature: float = None,
        max_tokens: int = None,
        **kwargs
    ) -> BaseLanguageModel:
        """
        指定されたプロバイダーとモデルでLLMインスタンスを取得

        Args:
            provider: LLMプロバイダー ('openai', 'anthropic', 'ollama', 'local')
            model: モデル名
            temperature: 温度パラメータ
            max_tokens: 最大トークン数
            **kwargs: その他のパラメータ

        Returns:
            LLMインスタンス
        """
        # デフォルト値の設定
        provider = provider or self.config.DEFAULT_LLM_PROVIDER
        temperature = temperature if temperature is not None else self.config.DEFAULT_TEMPERATURE
        max_tokens = max_tokens or self.config.DEFAULT_MAX_TOKENS

        # プロバイダー設定の取得
        provider_config = self.config.get_llm_config(provider)
        if not provider_config:
            raise ValueError(f"未対応のプロバイダー: {provider}")

        # モデル名の決定
        if model is None:
            model = provider_config.get('default_model')

        # キャッシュキーの生成
        cache_key = f"{provider}:{model}:{temperature}:{max_tokens}"

        # キャッシュから取得
        if cache_key in self._llm_cache:
            return self._llm_cache[cache_key]

        # プロバイダーに応じてLLMを初期化
        llm = self._create_llm(
            provider, model, temperature, max_tokens, provider_config, **kwargs
        )

        # キャッシュに保存
        self._llm_cache[cache_key] = llm
        return llm

    def _create_llm(
        self,
        provider: str,
        model: str,
        temperature: float,
        max_tokens: int,
        provider_config: Dict[str, Any],
        **kwargs
    ) -> BaseLanguageModel:
        """プロバイダーに応じてLLMインスタンスを作成"""

        if provider == 'openai':
            return self._create_openai_llm(
                model, temperature, max_tokens, provider_config, **kwargs
            )
        elif provider == 'anthropic':
            return self._create_anthropic_llm(
                model, temperature, max_tokens, provider_config, **kwargs
            )
        elif provider == 'ollama':
            return self._create_ollama_llm(
                model, temperature, provider_config, **kwargs
            )
        elif provider == 'local':
            return self._create_local_llm(
                model, temperature, max_tokens, provider_config, **kwargs
            )
        else:
            raise ValueError(f"未対応のプロバイダー: {provider}")

    def _create_openai_llm(
        self,
        model: str,
        temperature: float,
        max_tokens: int,
        provider_config: Dict[str, Any],
        **kwargs
    ) -> ChatOpenAI:
        """OpenAI LLMを作成"""
        api_key = provider_config.get('api_key')
        if not api_key:
            raise ValueError("OPENAI_API_KEY が設定されていません")

        return ChatOpenAI(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            openai_api_key=api_key,
            **kwargs
        )

    def _create_anthropic_llm(
        self,
        model: str,
        temperature: float,
        max_tokens: int,
        provider_config: Dict[str, Any],
        **kwargs
    ) -> ChatAnthropic:
        """Anthropic (Claude) LLMを作成"""
        api_key = provider_config.get('api_key')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY が設定されていません")

        return ChatAnthropic(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            anthropic_api_key=api_key,
            **kwargs
        )

    def _create_ollama_llm(
        self,
        model: str,
        temperature: float,
        provider_config: Dict[str, Any],
        **kwargs
    ) -> Ollama:
        """Ollama LLMを作成"""
        base_url = provider_config.get('base_url', 'http://localhost:11434')

        return Ollama(
            model=model,
            temperature=temperature,
            base_url=base_url,
            **kwargs
        )

    def _create_local_llm(
        self,
        model: str,
        temperature: float,
        max_tokens: int,
        provider_config: Dict[str, Any],
        **kwargs
    ) -> LlamaCpp:
        """ローカルLLM (llama.cpp) を作成"""
        model_path = provider_config.get('model_path')
        if not model_path:
            raise ValueError("LOCAL_MODEL_PATH が設定されていません")

        return LlamaCpp(
            model_path=model_path,
            temperature=temperature,
            max_tokens=max_tokens,
            n_ctx=4096,  # コンテキストサイズ
            **kwargs
        )

    def list_available_models(self) -> Dict[str, list]:
        """利用可能なモデルのリストを取得"""
        available_models = {}

        for provider, config in self.config.LLM_PROVIDERS.items():
            # APIキーや設定が存在するプロバイダーのみ
            if provider == 'openai' and config.get('api_key'):
                available_models[provider] = config['models']
            elif provider == 'anthropic' and config.get('api_key'):
                available_models[provider] = config['models']
            elif provider == 'ollama':
                available_models[provider] = config['models']
            elif provider == 'local' and config.get('model_path'):
                available_models[provider] = config['models']

        return available_models

    def clear_cache(self):
        """LLMキャッシュをクリア"""
        self._llm_cache.clear()
