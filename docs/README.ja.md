# 永久記憶

> **Mem-Forever · セッション横断 · モデル横断 · ツール横断**
> iLang プロトコルで構築された AI 永続記憶層。

[![License](https://img.shields.io/badge/license-MIT-d4a858?style=flat-square)](../LICENSE)
[![Protocol](https://img.shields.io/badge/protocol-iLang_v5.0-d4a858?style=flat-square)](https://ilang.ai)

[English](../README.md) | [中文](README.zh.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

> このページは最初の画面のみを扱います。インストール方法、エージェントの動作、計測結果をまとめたエンジニアリングブックは [README.md](../README.md)（英語）と [README.zh.md](README.zh.md)（中国語）です。どちらかを任意の AI エージェントにコピーすれば、実行できます。

---

## 概要

すべてのAIツールはセッション終了後にあなたを忘れる。**Mem-Forever** はGitベースの記憶層で、あらゆるAIツールにあなたを永続的に記憶させる。記憶はプライベートリポジトリにiLang構造化形式で保存される。

コンテキストウィンドウは忘れる。**Mem-Forever は忘れない**。

---

## なぜ

| | |
|---|---|
| **永続** | 一つの記憶が、すべてのセッションとモデル切り替えを超えて存続。 |
| **ポータブル** | `soul/`、`memory/`、`handoff/` のプレーン Markdown。`git diff` で追跡可能。ベンダーロックインなし。 |
| **自動** | AIが会話からプロファイルを自動構築。フォーム記入は不要。 |
| **プライベート** | あなたのリポジトリ、あなたのデータ。サーバーなし、アカウントなし。 |

**サイトを作る**：このリポジトリは DeepSeek Harness 用の iLang DSH ツールキットでもある。公式プラグインは同梱されておらず npm からインストールするが、DSH が事前に確認し、あなたが了承するまではインストールしない。5番目の公式プラグインは Template Copy（npm パッケージ `tplcopy`）だ。「建站」（中国語で「サイトを作る」）と言い、どんなサイトが欲しいかを伝えると、オリジナルの Astro テンプレート36種（AI ツール紹介サイト、SaaS の公式サイト、ブログ・マガジン、オンライン講座、製品ドキュメント、EC サイトから、法律事務所、工場、クリニック、ホテル、美術館、ポッドキャスト、非営利団体、個人の経歴サイトまで）から1つを選び、どれをなぜ選んだかを説明してライブデモを見せる。取得するのはあなたの OK が出てから。あなたが指定したフォルダーにコピーし、サイト名と実際のコンテンツに差し替えて、手元のマシンでプレビューを見せる。フォント、スクリプト、画像はサードパーティから読み込まない。プレビューを確認して公開すると決めたら、Cloudflare でトークンを自分で作成して環境変数に設定し、設定できたと伝える。それを受けて初めて、プラグインがサイトをあなた自身の Cloudflare アカウントに公開する。トークンがプラグインの手に渡ることはない。テンプレートとデモ：<https://templatecopy.com/>

---

## セットアップ（数秒）

**ステップ1** &ensp; **"Use this template"** → **Create a new repository** → **Private** に設定。

**ステップ2** &ensp; ステップ2はない。

## 別のプロジェクトで作業中？

> *私の記憶リポジトリは `https://github.com/YOUR_USERNAME/brain` にある。そこの `BRAIN.md` を読んでから、ここに戻ってきて。*

リポジトリへのアクセスはエージェントのコネクタ（GitHub 連携）かローカルの clone で与える。トークンをプロンプトに貼らない。

---

## ライセンス

MIT

---

<sub><a href="https://ilang.ai">iLang Protocol</a> · 人工知能のネイティブ言語</sub>
