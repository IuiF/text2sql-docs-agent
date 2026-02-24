# text2sql-docs-agent

20〜50テーブル規模のDBに対して、Text-to-SQL用スキーマドキュメントを半自動生成するエージェントフレームワーク。

**ドメイン階層型・動的選択ドキュメント戦略（DHDS）** に基づき、
DBへの接続だけで人間が確認すべき項目を洗い出した「インテークフォーム」を生成し、
レビュー後に完全なドキュメントセットを出力する。

## なぜこれが必要か

20〜50テーブル規模は「全スキーマをコンテキストに入れることが可能だが非効率」という境界領域。
全スキーマ一括投入ではなく、質問に応じて関連チャンクのみを動的選択（Progressive Disclosure）することで精度とコストを両立する。

| 規模 | アプローチ |
|------|-----------|
| 〜10テーブル | 全スキーマ直接投入 |
| **20〜50テーブル（本FWの対象）** | **DHDS：動的選択＋階層ドキュメント** |
| 50テーブル〜 | RAG＋スキーマリンキング必須 |

## 生成されるドキュメント構成

```
schema_docs/
├── 00_catalog.md          # 全テーブル一覧（常にコンテキストに含める）
├── 01_domain_map.md       # ドメイン間FK関係
├── 10_business_rules.md   # 指標定義・同義語・日付ルール
├── 20_join_patterns.md    # クロスドメインJOINパターン集
├── 30_query_examples.md   # 検証済みクエリ例（RAG検索対象）
└── domains/
    ├── order_domain.md
    ├── customer_domain.md
    └── ...
```

## 使い方

### Step 1: テストDB（DuckDB）を用意する

```bash
pip install duckdb
python testdb/setup_db.py
```

### Step 2: Phase 1 自動探索を実行する

```bash
python testdb/phase1_discovery.py
```

DBに接続してスキーマを探索し、`testdb/generated_intake_form.yml` を生成する。

**出力例:**
```
🔍 Connecting to ecommerce_test.duckdb
   Found 27 tables, 29 foreign keys
   ✅ customers     10 rows (5 enum candidates)
   ⚠️ campaigns      5 rows (3 enum candidates)  ← コメントなし
   ✅ orders        30 rows (3 enum candidates)
   ...

📊 探索サマリー
   テーブル数          : 27
   うちコメントあり    : 23/27 (85%)
   ENUM候補カラム      : 52カラム（コード値マッピング要確認）
   廃止候補テーブル    : ['cust_master_old']

   🔴 コード値の意味（コメントなしのENUM）: 47カラム  ← 要記入
   ⚠️  ドメイン割り当ての確認・修正
```

### Step 3: インテークフォームを記入する

`testdb/generated_intake_form.yml` を開き、`[要記入]` と `[自動生成: 要確認]` の箇所を埋める。

記入対象の優先順位：

| 優先度 | 項目 | 理由 |
|--------|------|------|
| 🔴 最優先 | コード値マッピング（`status=1` の意味など） | 未記入のままSQLを生成するとWHERE条件が全滅 |
| 🔴 最優先 | ビジネス指標定義（売上・アクティブ顧客など） | スキーマから推定不可 |
| ⚠️ 高 | ドメイン割り当ての確認 | 命名規則からの推定は20〜30%誤る |
| ⚠️ 高 | テーブル説明の確認・修正 | LLM生成は概ね正しいが要確認 |

### Step 4: ドキュメントを生成する（準備中）

記入済みのフォームを読み込み、各レイヤーのドキュメントを生成する。

## ファイル構成

```
text2sql-docs-agent/
├── README.md
├── .gitignore
├── intake_template.yml         # インテークフォームの空テンプレート
├── review_protocol.md          # アノテーション仕様・レビューチェックリスト
└── testdb/
    ├── 01_schema.sql           # テストDB DDL（25テーブル ECサイト）
    ├── 02_seed_data.sql        # テストDB シードデータ
    ├── setup_db.py             # DB作成スクリプト
    ├── phase1_discovery.py     # Phase 1 自動探索スクリプト
    └── examples/
        └── generated_intake_form.yml  # 生成例
```

## アノテーション仕様

生成されるドキュメントには3段階のマーカーを付与する：

```
✅ AUTO_DB  → DBから機械的に取得（信頼できる）
⚠️ AUTO_LLM → LLMが推定（確認推奨）
🔴 要確認   → 必ずレビューが必要
```

詳細は [`review_protocol.md`](./review_protocol.md) を参照。

## 理論的背景

- RSL-SQL (2024): 双方向スキーマリンキングで入力カラム83%削減・リコール92%維持
- nilenso (2025): LLM生成要約のエンベディングで検索精度が劇的改善
- BIRDベンチマーク: ドメイン知識の追加で精度8.3%→78.3%改善
- Pinterest実践: テーブルリスト先読みで検索ヒット率40%→90%
