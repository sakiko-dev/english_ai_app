# English AI App Starter

Duolingo風の英語学習アプリの最小構成です。

## 入っている機能

- 会社英語
- TOEIC
- 日常会話
- 英作文
- ブラウザ音声入力
- 模範英文の読み上げ
- XP
- レベル
- ストリーク
- 苦手分野記録
- 間違い復習
- SQLite保存

## 起動方法

### 1. 仮想環境を作成

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Mac / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. 必要パッケージを入れる

```bash
pip install -r requirements.txt
```

### 3. 起動

```bash
python app.py
```

ブラウザで以下を開いてください。

```text
http://127.0.0.1:5000
```

## iPhoneで使う場合

PCとiPhoneを同じWi-Fiに接続し、PCのローカルIPアドレスを調べます。

例:

```text
http://192.168.1.10:5000
```

Safariで開きます。

音声入力はブラウザによって動作が異なります。Chrome系ブラウザの方が安定する場合があります。

## 次に追加しやすい機能

- OpenAI APIによる文法添削
- 音声ファイルの保存
- 発音スコア
- TOEIC Part別問題
- ログイン
- AI会話
- PWA化
