# 📚 NotebookLM RAG Chat

GoogleのNotebookLMにインスパイアされた、RAG（Retrieval-Augmented Generation）ベースのチャットアプリケーションです。LangChain、Flask、複数のLLMプロバイダーをサポートし、クローズドモード（RAGのみ）とオープンモード（RAG + Web検索）の切り替えが可能です。

## ✨ 主な機能

### 🎯 コアな機能
- **RAGシステム**: アップロードされたドキュメントに基づいて正確な回答を生成
- **2つの動作モード**:
  - 🔒 **クローズドモード**: RAGのみを使用（与えられたソースのみ）
  - 🌐 **オープンモード**: RAG + Web検索を併用
- **複数のLLMをサポート**:
  - OpenAI (GPT-4, GPT-3.5など)
  - Anthropic (Claude 3シリーズ)
  - Ollama (ローカルモデル: Llama2, Mistral, Mixtralなど)
  - llama.cpp (カスタムローカルモデル)

### 📄 ドキュメント管理
- **対応ファイル形式**: TXT, PDF, DOCX, MD, HTML, JSON
- **ファイルアップロード**: 複数ファイルの一括アップロード
- **テキスト直接入力**: ナレッジとしてテキストを直接追加
- **ベクトルストア**: Chromaを使用した永続化

### ⚙️ カスタマイズ可能な設定
- **システムプロンプト**: AIの振る舞いをカスタマイズ
- **Temperature調整**: 回答の創造性を制御
- **LLMモデル選択**: プロバイダーごとに複数のモデルから選択

## 🚀 セットアップ

### 必要な環境
- Python 3.8以上
- pip (Pythonパッケージマネージャー)

### インストール手順

1. **リポジトリのクローン**
```bash
git clone <your-repository-url>
cd notebooklm-rag-chat
```

2. **仮想環境の作成（推奨）**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

3. **依存パッケージのインストール**
```bash
pip install -r requirements.txt
```

4. **環境変数の設定**
```bash
cp .env.example .env
```

`.env` ファイルを編集して、使用するLLMのAPIキーを設定してください：

```env
# 必須: OpenAIを使用する場合
OPENAI_API_KEY=sk-your-openai-api-key-here

# 必須: Claudeを使用する場合
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# オプション: デフォルトのLLMプロバイダー
DEFAULT_LLM_PROVIDER=openai
```

### API Keyの取得方法

#### OpenAI
1. [OpenAI Platform](https://platform.openai.com/)にアクセス
2. アカウント作成・ログイン
3. API Keys セクションで新しいキーを生成
4. キーを `.env` ファイルの `OPENAI_API_KEY` に設定

#### Anthropic (Claude)
1. [Anthropic Console](https://console.anthropic.com/)にアクセス
2. アカウント作成・ログイン
3. API Keys セクションで新しいキーを生成
4. キーを `.env` ファイルの `ANTHROPIC_API_KEY` に設定

#### Ollama (ローカルLLM)
1. [Ollama](https://ollama.ai/)をインストール
2. モデルをダウンロード:
   ```bash
   ollama pull llama2
   ollama pull mistral
   ```
3. Ollamaサーバーが起動していることを確認
4. APIキーは不要（ローカルで動作）

## 🎮 使い方

### アプリケーションの起動

```bash
python app.py
```

ブラウザで http://127.0.0.1:5000 にアクセスしてください。

### 基本的な使い方

1. **ナレッジの追加**
   - 左サイドバーの「ナレッジ管理」セクションからファイルをアップロード
   - または、テキストを直接入力して追加

2. **モードの選択**
   - 🔒 **クローズドモード**: アップロードしたドキュメントのみを参照
   - 🌐 **オープンモード**: ドキュメント + Web検索を併用

3. **LLMの設定**
   - プロバイダーとモデルを選択
   - Temperature（0.0-1.0）で回答の創造性を調整
   - システムプロンプトでAIの振る舞いをカスタマイズ

4. **チャット**
   - 下部のテキストボックスに質問を入力
   - 回答とともに参照したソースが表示されます

## 📁 プロジェクト構造

```
notebooklm-rag-chat/
├── app.py                  # Flaskアプリケーション
├── config.py               # 設定管理
├── requirements.txt        # Pythonパッケージ
├── .env.example           # 環境変数のテンプレート
├── models/
│   ├── llm_manager.py     # LLMマネージャー
│   └── rag_system.py      # RAGシステム
├── static/
│   ├── css/
│   │   └── style.css      # スタイルシート
│   └── js/
│       └── app.js         # フロントエンドJS
├── templates/
│   └── index.html         # HTMLテンプレート
├── knowledge/             # アップロードされたファイル
└── vectorstore/           # ベクトルストア（永続化）
```

## 🔧 設定オプション

### 環境変数

| 変数名 | デフォルト値 | 説明 |
|--------|-------------|------|
| `OPENAI_API_KEY` | - | OpenAI APIキー |
| `ANTHROPIC_API_KEY` | - | Anthropic APIキー |
| `DEFAULT_LLM_PROVIDER` | `openai` | デフォルトのLLMプロバイダー |
| `DEFAULT_TEMPERATURE` | `0.7` | デフォルトのTemperature |
| `DEFAULT_MAX_TOKENS` | `2000` | 最大トークン数 |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | エンベディングモデル |
| `CHUNK_SIZE` | `1000` | テキスト分割のチャンクサイズ |
| `CHUNK_OVERLAP` | `200` | チャンク間のオーバーラップ |
| `TOP_K_RESULTS` | `4` | RAG検索で取得する結果数 |
| `ENABLE_WEB_SEARCH` | `True` | Web検索の有効化 |

## 🛠️ トラブルシューティング

### よくある問題

#### 1. `OPENAI_API_KEY が設定されていません`
- `.env` ファイルが存在し、正しいAPIキーが設定されているか確認
- `.env.example` をコピーして `.env` を作成したか確認

#### 2. モジュールが見つからない
```bash
pip install -r requirements.txt
```
を実行して、すべての依存パッケージをインストールしてください。

#### 3. ポート5000が既に使用されている
`.env` ファイルで別のポートを指定:
```env
PORT=8000
```

#### 4. Chromaのエラー
ベクトルストアをクリア:
```bash
rm -rf vectorstore/
```

## 🎨 カスタマイズ

### システムプロンプトの例

**技術サポートBot**:
```
あなたは親切な技術サポート担当者です。
ユーザーの質問に対して、ステップバイステップで分かりやすく説明してください。
技術用語を使う際は、必ず説明を加えてください。
```

**学術アシスタント**:
```
あなたは学術論文を専門とするアシスタントです。
提供されたドキュメントから正確な引用を行い、
出典を明示した上で回答してください。
```

**カジュアルチャット**:
```
あなたはフレンドリーで親しみやすいアシスタントです。
リラックスした口調で、分かりやすく説明してください。
```

## 📊 API エンドポイント

| エンドポイント | メソッド | 説明 |
|---------------|---------|------|
| `/` | GET | メインページ |
| `/api/config` | GET | 設定の取得 |
| `/api/config` | POST | 設定の更新 |
| `/api/chat` | POST | チャット（質問応答） |
| `/api/upload` | POST | ファイルアップロード |
| `/api/knowledge/text` | POST | テキストナレッジ追加 |
| `/api/knowledge/clear` | POST | ナレッジベースクリア |
| `/api/stats` | GET | 統計情報取得 |
| `/api/health` | GET | ヘルスチェック |

## 🤝 貢献

プルリクエストを歓迎します！大きな変更の場合は、まずissueを開いて変更内容を議論してください。

## 📝 ライセンス

このプロジェクトはMITライセンスの下で公開されています。

## 🙏 謝辞

- Google NotebookLM - インスピレーションの源
- LangChain - RAGとLLMオーケストレーションのフレームワーク
- Flask - Webフレームワーク
- Chroma - ベクトルストア

## 📞 サポート

問題が発生した場合は、GitHubのIssuesセクションで報告してください。

---

**楽しいチャット体験を！** 🎉
