import os
from typing import List, Dict, Any, Optional
from pathlib import Path
import json

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader,
    UnstructuredMarkdownLoader,
    UnstructuredHTMLLoader
)
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document
from langchain_community.tools import DuckDuckGoSearchRun

from config import Config
from models.llm_manager import LLMManager


class RAGSystem:
    """RAG (Retrieval-Augmented Generation) システム"""

    def __init__(self):
        self.config = Config()
        self.llm_manager = LLMManager()
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config.EMBEDDING_MODEL
        )
        self.vectorstore = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.CHUNK_SIZE,
            chunk_overlap=self.config.CHUNK_OVERLAP,
            length_function=len,
        )
        self.web_search = DuckDuckGoSearchRun() if self.config.ENABLE_WEB_SEARCH else None

        # ベクトルストアの読み込み
        self._load_vectorstore()

    def _load_vectorstore(self):
        """既存のベクトルストアを読み込む"""
        if os.path.exists(self.config.VECTORSTORE_DIR) and os.listdir(self.config.VECTORSTORE_DIR):
            try:
                self.vectorstore = Chroma(
                    persist_directory=self.config.VECTORSTORE_DIR,
                    embedding_function=self.embeddings
                )
                print(f"ベクトルストアを読み込みました: {self.vectorstore._collection.count()} ドキュメント")
            except Exception as e:
                print(f"ベクトルストア読み込みエラー: {e}")
                self.vectorstore = None

    def add_documents_from_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """
        ファイルからドキュメントを追加

        Args:
            file_paths: ファイルパスのリスト

        Returns:
            処理結果の辞書
        """
        results = {
            'success': [],
            'failed': [],
            'total_chunks': 0
        }

        all_documents = []

        for file_path in file_paths:
            try:
                # ファイルの読み込み
                documents = self._load_document(file_path)

                if documents:
                    # テキストの分割
                    chunks = self.text_splitter.split_documents(documents)
                    all_documents.extend(chunks)
                    results['success'].append(file_path)
                    results['total_chunks'] += len(chunks)
                else:
                    results['failed'].append({
                        'file': file_path,
                        'error': 'ドキュメントを読み込めませんでした'
                    })

            except Exception as e:
                results['failed'].append({
                    'file': file_path,
                    'error': str(e)
                })

        # ベクトルストアに追加
        if all_documents:
            if self.vectorstore is None:
                self.vectorstore = Chroma.from_documents(
                    documents=all_documents,
                    embedding=self.embeddings,
                    persist_directory=self.config.VECTORSTORE_DIR
                )
            else:
                self.vectorstore.add_documents(all_documents)

            # 永続化
            self.vectorstore.persist()

        return results

    def _load_document(self, file_path: str) -> List[Document]:
        """ファイル形式に応じてドキュメントを読み込む"""
        file_extension = Path(file_path).suffix.lower()

        loaders = {
            '.txt': TextLoader,
            '.pdf': PyPDFLoader,
            '.docx': Docx2txtLoader,
            '.md': UnstructuredMarkdownLoader,
            '.html': UnstructuredHTMLLoader,
        }

        if file_extension == '.json':
            # JSONファイルの特別処理
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                text = json.dumps(data, ensure_ascii=False, indent=2)
                return [Document(page_content=text, metadata={'source': file_path})]

        loader_class = loaders.get(file_extension)
        if not loader_class:
            raise ValueError(f"未対応のファイル形式: {file_extension}")

        loader = loader_class(file_path)
        return loader.load()

    def add_text_knowledge(self, text: str, metadata: Optional[Dict] = None) -> bool:
        """
        テキストをナレッジとして追加

        Args:
            text: 追加するテキスト
            metadata: メタデータ

        Returns:
            成功したかどうか
        """
        try:
            # ドキュメントの作成
            document = Document(
                page_content=text,
                metadata=metadata or {}
            )

            # テキストの分割
            chunks = self.text_splitter.split_documents([document])

            # ベクトルストアに追加
            if self.vectorstore is None:
                self.vectorstore = Chroma.from_documents(
                    documents=chunks,
                    embedding=self.embeddings,
                    persist_directory=self.config.VECTORSTORE_DIR
                )
            else:
                self.vectorstore.add_documents(chunks)

            # 永続化
            self.vectorstore.persist()
            return True

        except Exception as e:
            print(f"テキスト追加エラー: {e}")
            return False

    def query(
        self,
        question: str,
        mode: str = 'closed',
        system_prompt: Optional[str] = None,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
        **llm_kwargs
    ) -> Dict[str, Any]:
        """
        質問に対する回答を生成

        Args:
            question: 質問
            mode: 'closed' (RAGのみ) または 'open' (Web検索併用)
            system_prompt: システムプロンプト
            llm_provider: LLMプロバイダー
            llm_model: LLMモデル
            **llm_kwargs: LLMの追加パラメータ

        Returns:
            回答と関連情報を含む辞書
        """
        if mode not in ['closed', 'open']:
            raise ValueError("mode は 'closed' または 'open' である必要があります")

        # LLMの取得
        llm = self.llm_manager.get_llm(
            provider=llm_provider,
            model=llm_model,
            **llm_kwargs
        )

        # システムプロンプトの設定
        if system_prompt is None:
            system_prompt = self.config.DEFAULT_SYSTEM_PROMPT

        # プロンプトテンプレートの作成
        prompt_template = f"""{system_prompt}

以下のコンテキスト情報を使用して、質問に答えてください。
コンテキストに関連する情報がない場合は、その旨を伝えてください。

コンテキスト:
{{context}}

質問: {{question}}

回答:"""

        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )

        # クローズドモード: RAGのみ
        if mode == 'closed':
            return self._query_closed(question, llm, prompt)

        # オープンモード: RAG + Web検索
        else:
            return self._query_open(question, llm, prompt)

    def _query_closed(self, question: str, llm, prompt) -> Dict[str, Any]:
        """クローズドモードでの質問応答 (RAGのみ)"""
        if self.vectorstore is None:
            return {
                'answer': 'ナレッジベースが空です。まずドキュメントを追加してください。',
                'sources': [],
                'mode': 'closed'
            }

        # RetrievalQAチェーンの作成
        qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(
                search_kwargs={"k": self.config.TOP_K_RESULTS}
            ),
            return_source_documents=True,
            chain_type_kwargs={"prompt": prompt}
        )

        # 質問の実行
        result = qa_chain({"query": question})

        # ソースの整形
        sources = []
        for doc in result.get('source_documents', []):
            sources.append({
                'content': doc.page_content,  # 全文を返す
                'content_preview': doc.page_content[:200] + ('...' if len(doc.page_content) > 200 else ''),  # プレビュー用
                'metadata': doc.metadata,
                'type': 'rag'
            })

        return {
            'answer': result['result'],
            'sources': sources,
            'mode': 'closed'
        }

    def _query_open(self, question: str, llm, prompt) -> Dict[str, Any]:
        """オープンモードでの質問応答 (RAG + Web検索)"""
        # RAGから情報を取得
        rag_context = ""
        rag_sources = []

        if self.vectorstore is not None:
            docs = self.vectorstore.similarity_search(
                question,
                k=self.config.TOP_K_RESULTS
            )
            for doc in docs:
                rag_context += doc.page_content + "\n\n"
                rag_sources.append({
                    'content': doc.page_content,  # 全文を返す
                    'content_preview': doc.page_content[:200] + ('...' if len(doc.page_content) > 200 else ''),  # プレビュー用
                    'metadata': doc.metadata,
                    'type': 'rag'
                })

        # Web検索から情報を取得
        web_context = ""
        web_sources = []

        if self.web_search:
            try:
                search_results = self.web_search.run(question)
                web_context = search_results
                web_sources.append({
                    'content': search_results,  # 全文を返す
                    'content_preview': search_results[:200] + ('...' if len(search_results) > 200 else ''),  # プレビュー用
                    'metadata': {'source': 'web_search'},
                    'type': 'web'
                })
            except Exception as e:
                print(f"Web検索エラー: {e}")

        # コンテキストの結合
        combined_context = f"【ナレッジベース】\n{rag_context}\n\n【Web検索結果】\n{web_context}"

        # LLMで回答生成
        formatted_prompt = prompt.format(context=combined_context, question=question)
        answer = llm.predict(formatted_prompt)

        return {
            'answer': answer,
            'sources': rag_sources + web_sources,
            'mode': 'open'
        }

    def clear_vectorstore(self) -> bool:
        """ベクトルストアをクリア"""
        try:
            if self.vectorstore:
                self.vectorstore = None

            # ディレクトリのクリア
            import shutil
            if os.path.exists(self.config.VECTORSTORE_DIR):
                shutil.rmtree(self.config.VECTORSTORE_DIR)
                os.makedirs(self.config.VECTORSTORE_DIR)

            return True
        except Exception as e:
            print(f"ベクトルストアクリアエラー: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """統計情報を取得"""
        stats = {
            'total_documents': 0,
            'vectorstore_exists': self.vectorstore is not None
        }

        if self.vectorstore:
            try:
                stats['total_documents'] = self.vectorstore._collection.count()
            except:
                pass

        return stats
