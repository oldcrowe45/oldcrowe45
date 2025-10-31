// グローバル変数
let sessionId = null;
let currentConfig = {
    mode: 'closed',
    llm_provider: 'openai',
    llm_model: null,
    system_prompt: '',
    temperature: 0.7
};

// DOM要素
const elements = {
    // APIキー設定
    openaiApiKey: document.getElementById('openai-api-key'),
    anthropicApiKey: document.getElementById('anthropic-api-key'),
    openaiStatus: document.getElementById('openai-status'),
    anthropicStatus: document.getElementById('anthropic-status'),
    saveApiKeysBtn: document.getElementById('save-api-keys-btn'),

    // モード切替
    closedModeBtn: document.getElementById('closed-mode-btn'),
    openModeBtn: document.getElementById('open-mode-btn'),

    // LLM設定
    llmProvider: document.getElementById('llm-provider'),
    llmModel: document.getElementById('llm-model'),
    temperature: document.getElementById('temperature'),
    tempValue: document.getElementById('temp-value'),
    systemPrompt: document.getElementById('system-prompt'),
    saveConfigBtn: document.getElementById('save-config-btn'),

    // ナレッジ管理
    fileInput: document.getElementById('file-input'),
    uploadBtn: document.getElementById('upload-btn'),
    knowledgeTitle: document.getElementById('knowledge-title'),
    knowledgeText: document.getElementById('knowledge-text'),
    addTextBtn: document.getElementById('add-text-btn'),
    clearKnowledgeBtn: document.getElementById('clear-knowledge-btn'),

    // チャット
    chatMessages: document.getElementById('chat-messages'),
    userInput: document.getElementById('user-input'),
    sendBtn: document.getElementById('send-btn'),

    // 統計
    docCount: document.getElementById('doc-count')
};

// 初期化
document.addEventListener('DOMContentLoaded', async () => {
    await loadApiKeys();
    await loadConfig();
    await updateStats();
    setupEventListeners();
});

// イベントリスナーのセットアップ
function setupEventListeners() {
    // APIキー設定
    elements.saveApiKeysBtn.addEventListener('click', saveApiKeys);

    // モード切替
    elements.closedModeBtn.addEventListener('click', () => setMode('closed'));
    elements.openModeBtn.addEventListener('click', () => setMode('open'));

    // LLM設定
    elements.llmProvider.addEventListener('change', updateModelOptions);
    elements.temperature.addEventListener('input', (e) => {
        elements.tempValue.textContent = e.target.value;
    });
    elements.saveConfigBtn.addEventListener('click', saveConfig);

    // ナレッジ管理
    elements.uploadBtn.addEventListener('click', uploadFiles);
    elements.addTextBtn.addEventListener('click', addTextKnowledge);
    elements.clearKnowledgeBtn.addEventListener('click', clearKnowledge);

    // チャット
    elements.sendBtn.addEventListener('click', sendMessage);
    elements.userInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
}

// 設定の読み込み
async function loadConfig() {
    try {
        const params = sessionId ? `?session_id=${sessionId}` : '';
        const response = await fetch(`/api/config${params}`);
        const data = await response.json();

        currentConfig = data.config;
        const availableModels = data.available_models;

        // UI更新
        updateModeUI(currentConfig.mode);
        elements.llmProvider.value = currentConfig.llm_provider;
        elements.systemPrompt.value = currentConfig.system_prompt;
        elements.temperature.value = currentConfig.temperature;
        elements.tempValue.textContent = currentConfig.temperature;

        // モデルオプションの更新
        updateModelOptions(availableModels);

    } catch (error) {
        console.error('設定の読み込みエラー:', error);
        showNotification('設定の読み込みに失敗しました', 'error');
    }
}

// モデルオプションの更新
function updateModelOptions(availableModels = null) {
    const provider = elements.llmProvider.value;

    if (!availableModels) {
        // プロバイダー変更時に再取得
        loadConfig();
        return;
    }

    // モデル選択をクリア
    elements.llmModel.innerHTML = '<option value="">デフォルト</option>';

    if (availableModels[provider]) {
        availableModels[provider].forEach(model => {
            const option = document.createElement('option');
            option.value = model;
            option.textContent = model;
            elements.llmModel.appendChild(option);
        });
    }

    if (currentConfig.llm_model) {
        elements.llmModel.value = currentConfig.llm_model;
    }
}

// 設定の保存
async function saveConfig() {
    const config = {
        session_id: sessionId,
        mode: currentConfig.mode,
        llm_provider: elements.llmProvider.value,
        llm_model: elements.llmModel.value || null,
        system_prompt: elements.systemPrompt.value,
        temperature: parseFloat(elements.temperature.value)
    };

    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });

        const data = await response.json();
        sessionId = data.session_id;
        currentConfig = data.config;

        showNotification('設定を保存しました', 'success');
    } catch (error) {
        console.error('設定の保存エラー:', error);
        showNotification('設定の保存に失敗しました', 'error');
    }
}

// モードの設定
function setMode(mode) {
    currentConfig.mode = mode;
    updateModeUI(mode);
    saveConfig();
}

// モードUIの更新
function updateModeUI(mode) {
    if (mode === 'closed') {
        elements.closedModeBtn.classList.add('active');
        elements.openModeBtn.classList.remove('active');
    } else {
        elements.closedModeBtn.classList.remove('active');
        elements.openModeBtn.classList.add('active');
    }
}

// ファイルアップロード
async function uploadFiles() {
    const files = elements.fileInput.files;

    if (files.length === 0) {
        showNotification('ファイルを選択してください', 'warning');
        return;
    }

    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    elements.uploadBtn.disabled = true;
    elements.uploadBtn.textContent = 'アップロード中...';

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            showNotification(
                `${data.success.length}個のファイルをアップロードしました (${data.total_chunks}チャンク)`,
                'success'
            );

            if (data.failed.length > 0) {
                console.error('失敗したファイル:', data.failed);
            }

            elements.fileInput.value = '';
            await updateStats();
        } else {
            showNotification(data.error || 'アップロードに失敗しました', 'error');
        }
    } catch (error) {
        console.error('アップロードエラー:', error);
        showNotification('アップロードに失敗しました', 'error');
    } finally {
        elements.uploadBtn.disabled = false;
        elements.uploadBtn.textContent = 'アップロード';
    }
}

// テキストナレッジの追加
async function addTextKnowledge() {
    const title = elements.knowledgeTitle.value.trim();
    const text = elements.knowledgeText.value.trim();

    if (!text) {
        showNotification('テキストを入力してください', 'warning');
        return;
    }

    elements.addTextBtn.disabled = true;
    elements.addTextBtn.textContent = '追加中...';

    try {
        const response = await fetch('/api/knowledge/text', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, title: title || 'Untitled' })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('ナレッジを追加しました', 'success');
            elements.knowledgeTitle.value = '';
            elements.knowledgeText.value = '';
            await updateStats();
        } else {
            showNotification(data.error || 'ナレッジの追加に失敗しました', 'error');
        }
    } catch (error) {
        console.error('ナレッジ追加エラー:', error);
        showNotification('ナレッジの追加に失敗しました', 'error');
    } finally {
        elements.addTextBtn.disabled = false;
        elements.addTextBtn.textContent = '追加';
    }
}

// ナレッジベースのクリア
async function clearKnowledge() {
    if (!confirm('本当にすべてのナレッジをクリアしますか？この操作は取り消せません。')) {
        return;
    }

    elements.clearKnowledgeBtn.disabled = true;
    elements.clearKnowledgeBtn.textContent = 'クリア中...';

    try {
        const response = await fetch('/api/knowledge/clear', {
            method: 'POST'
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('ナレッジベースをクリアしました', 'success');
            await updateStats();
        } else {
            showNotification(data.error || 'クリアに失敗しました', 'error');
        }
    } catch (error) {
        console.error('クリアエラー:', error);
        showNotification('クリアに失敗しました', 'error');
    } finally {
        elements.clearKnowledgeBtn.disabled = false;
        elements.clearKnowledgeBtn.textContent = 'ナレッジをクリア';
    }
}

// 統計情報の更新
async function updateStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();

        elements.docCount.textContent = `ドキュメント: ${data.total_documents}`;
    } catch (error) {
        console.error('統計取得エラー:', error);
    }
}

// メッセージ送信
async function sendMessage() {
    const question = elements.userInput.value.trim();

    if (!question) {
        return;
    }

    // ユーザーメッセージを表示
    addMessage('user', question);
    elements.userInput.value = '';

    // 送信ボタンを無効化
    elements.sendBtn.disabled = true;
    elements.sendBtn.textContent = '送信中...';

    // ローディングメッセージ
    const loadingId = addMessage('assistant', '考え中...', true);

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question,
                session_id: sessionId
            })
        });

        const data = await response.json();

        // ローディングメッセージを削除
        removeMessage(loadingId);

        if (response.ok) {
            // アシスタントの回答を表示
            addMessage('assistant', data.answer, false, data.sources, data.mode);
        } else {
            addMessage('assistant', `エラー: ${data.error}`, false);
        }
    } catch (error) {
        console.error('メッセージ送信エラー:', error);
        removeMessage(loadingId);
        addMessage('assistant', 'エラーが発生しました。もう一度お試しください。', false);
    } finally {
        elements.sendBtn.disabled = false;
        elements.sendBtn.textContent = '送信';
    }
}

// メッセージの追加
function addMessage(role, content, isLoading = false, sources = null, mode = null) {
    const messageId = `msg-${Date.now()}`;
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    messageDiv.id = messageId;

    const header = document.createElement('div');
    header.className = 'message-header';
    header.textContent = role === 'user' ? '👤 あなた' : '🤖 アシスタント';

    if (mode) {
        const modeBadge = document.createElement('span');
        modeBadge.className = 'source-badge';
        modeBadge.textContent = mode === 'closed' ? '🔒 クローズド' : '🌐 オープン';
        header.appendChild(modeBadge);
    }

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;

    if (isLoading) {
        const loadingSpan = document.createElement('span');
        loadingSpan.className = 'loading';
        contentDiv.appendChild(loadingSpan);
    }

    messageDiv.appendChild(header);
    messageDiv.appendChild(contentDiv);

    // ソースの追加
    if (sources && sources.length > 0) {
        const sourcesDiv = document.createElement('div');
        sourcesDiv.className = 'message-sources';

        const sourcesHeader = document.createElement('h4');
        sourcesHeader.textContent = '📚 参照ソース';
        sourcesDiv.appendChild(sourcesHeader);

        sources.forEach((source, index) => {
            const sourceItem = document.createElement('div');
            sourceItem.className = 'source-item';

            // バッジとメタデータ
            const sourceHeader = document.createElement('div');
            sourceHeader.className = 'source-header';

            const badge = document.createElement('span');
            badge.className = 'source-badge';
            badge.textContent = source.type === 'web' ? '🌐 Web' : '📄 RAG';
            sourceHeader.appendChild(badge);

            // ソースファイル名の表示
            if (source.metadata && source.metadata.source) {
                const sourceName = document.createElement('span');
                sourceName.className = 'source-name';
                sourceName.textContent = source.metadata.source;
                sourceHeader.appendChild(sourceName);
            }

            // 展開/折りたたみボタン
            const fullContent = source.content || source.content_preview || '';
            const previewContent = source.content_preview || (fullContent.length > 200 ? fullContent.substring(0, 200) + '...' : fullContent);
            const hasFullContent = fullContent.length > 200 || (source.content_preview && fullContent !== previewContent);

            const toggleBtn = document.createElement('button');
            toggleBtn.className = 'source-toggle-btn';
            toggleBtn.textContent = hasFullContent ? '▼ 原文を表示' : '';
            toggleBtn.style.display = hasFullContent ? 'inline-block' : 'none';
            sourceHeader.appendChild(toggleBtn);

            sourceItem.appendChild(sourceHeader);

            // プレビュー部分
            const previewDiv = document.createElement('div');
            previewDiv.className = 'source-preview';
            previewDiv.textContent = previewContent;
            sourceItem.appendChild(previewDiv);

            // 全文部分（初期は非表示）
            const fullDiv = document.createElement('div');
            fullDiv.className = 'source-full';
            fullDiv.textContent = fullContent;
            fullDiv.style.display = 'none';
            sourceItem.appendChild(fullDiv);

            // 展開/折りたたみのイベント
            toggleBtn.addEventListener('click', () => {
                const isExpanded = fullDiv.style.display !== 'none';
                if (isExpanded) {
                    fullDiv.style.display = 'none';
                    previewDiv.style.display = 'block';
                    toggleBtn.textContent = '▼ 原文を表示';
                } else {
                    fullDiv.style.display = 'block';
                    previewDiv.style.display = 'none';
                    toggleBtn.textContent = '▲ 原文を折りたたむ';
                }
            });

            sourcesDiv.appendChild(sourceItem);
        });

        messageDiv.appendChild(sourcesDiv);
    }

    // ウェルカムメッセージを削除
    const welcomeMessage = elements.chatMessages.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }

    elements.chatMessages.appendChild(messageDiv);
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;

    return messageId;
}

// メッセージの削除
function removeMessage(messageId) {
    const message = document.getElementById(messageId);
    if (message) {
        message.remove();
    }
}

// APIキーの読み込み
async function loadApiKeys() {
    try {
        const response = await fetch('/api/api-keys');
        const data = await response.json();

        // マスクされたキーをプレースホルダーとして設定
        if (data.has_openai) {
            elements.openaiApiKey.placeholder = data.openai_api_key || 'sk-...';
            elements.openaiApiKey.value = '';
            elements.openaiStatus.textContent = '✓ 設定済み';
            elements.openaiStatus.style.color = '#34a853';
        } else {
            elements.openaiApiKey.placeholder = 'sk-...';
            elements.openaiApiKey.value = '';
            elements.openaiStatus.textContent = '';
        }

        if (data.has_anthropic) {
            elements.anthropicApiKey.placeholder = data.anthropic_api_key || 'sk-ant-...';
            elements.anthropicApiKey.value = '';
            elements.anthropicStatus.textContent = '✓ 設定済み';
            elements.anthropicStatus.style.color = '#34a853';
        } else {
            elements.anthropicApiKey.placeholder = 'sk-ant-...';
            elements.anthropicApiKey.value = '';
            elements.anthropicStatus.textContent = '';
        }
    } catch (error) {
        console.error('APIキーの読み込みエラー:', error);
    }
}

// APIキーの保存
async function saveApiKeys() {
    const openaiKey = elements.openaiApiKey.value.trim();
    const anthropicKey = elements.anthropicApiKey.value.trim();

    // 空の場合は送信しない（既存のキーを維持）
    const apiKeys = {};
    if (openaiKey) {
        apiKeys.openai_api_key = openaiKey;
    }
    if (anthropicKey) {
        apiKeys.anthropic_api_key = anthropicKey;
    }

    // どちらのキーも更新されていない場合はエラー
    if (Object.keys(apiKeys).length === 0) {
        showNotification('APIキーを入力してください', 'warning');
        return;
    }

    elements.saveApiKeysBtn.disabled = true;
    elements.saveApiKeysBtn.textContent = '保存中...';

    try {
        const response = await fetch('/api/api-keys', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(apiKeys)
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('APIキーを保存しました', 'success');
            // 設定を再読み込みして更新された利用可能なモデルを取得
            await loadApiKeys();
            await loadConfig();
        } else {
            showNotification(data.error || 'APIキーの保存に失敗しました', 'error');
        }
    } catch (error) {
        console.error('APIキー保存エラー:', error);
        showNotification('APIキーの保存に失敗しました', 'error');
    } finally {
        elements.saveApiKeysBtn.disabled = false;
        elements.saveApiKeysBtn.textContent = 'APIキーを保存';
    }
}

// 通知の表示
function showNotification(message, type = 'info') {
    // 簡易的な通知（改善の余地あり）
    const colors = {
        success: '#34a853',
        error: '#ea4335',
        warning: '#fbbc04',
        info: '#4285f4'
    };

    const notification = document.createElement('div');
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        background: ${colors[type]};
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
        z-index: 1000;
        animation: slideIn 0.3s ease-out;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.opacity = '0';
        notification.style.transition = 'opacity 0.3s';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}
