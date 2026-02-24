# ドキュメント生成エージェント：レビュープロトコル

## 全体ワークフロー

```
Phase 1: 自動探索（DB接続のみ）
    エージェントがDBに接続し、スキーマ・サンプル・統計を収集
    ↓
Phase 2: インテークフォーム生成
    探索結果を基に docs_agent_intake_template.yml に自動入力
    「わからない項目」を [要記入] / [要確認] としてマーク
    ↓
Phase 3: 人間によるフォーム記入（2〜4時間）
    ← ここが唯一の人間作業
    ↓
Phase 4: ドキュメント生成
    フォームを読み込み、アノテーション付きドキュメントを生成
    ↓
Phase 5: 差分レビュー
    レビューチェックリストに沿って確認・承認
```

---

## アノテーション仕様

生成されたドキュメント内の全ての記述には、以下の形式でソースと信頼度を付与します。

### アノテーション記法

Markdownコメントとして埋め込みます：

```markdown
<!-- ANNOTATION
source: AUTO_DB | AUTO_LLM | HUMAN | ARTIFACT
confidence: HIGH | MEDIUM | LOW
review: REQUIRED | RECOMMENDED | OK
reason: 理由（review: REQUIRED / RECOMMENDED の場合のみ）
-->
実際の内容
```

### ソース分類

| ソース | 意味 | デフォルト信頼度 |
|--------|------|----------------|
| `AUTO_DB` | INFORMATION_SCHEMA/クエリから機械的に取得 | HIGH |
| `AUTO_LLM` | LLMがスキーマやサンプルから推定 | MEDIUM |
| `HUMAN` | インテークフォームに人間が記入 | HIGH |
| `ARTIFACT` | dbt/LookML/クエリログから抽出 | MEDIUM |

### レビュー判定ロジック

```
AUTO_DB  → review: OK（ほぼ正確）
AUTO_LLM → 以下のルールを適用:
  ├ テーブル要約      → review: RECOMMENDED（意味的な誤りが20-30%）
  ├ ドメイン推定      → review: REQUIRED（組織構造は推定不可）
  ├ コード値の意味    → review: REQUIRED（必ずハルシネーション候補）
  ├ JOINパターン      → review: RECOMMENDED（FK経路の正誤は確認が必要）
  └ クエリ例のSQL     → review: REQUIRED（実行して結果を確認するまで信用しない）
HUMAN    → review: OK（人間が入力済み）
ARTIFACT → review: RECOMMENDED（ドキュメントの鮮度が不明）
```

---

## 生成ドキュメントの視覚的マーキング

レビュー者が素早く判断できるよう、本文中に可視マーカーを埋め込みます。

### マーカー凡例

```markdown
✅ AUTO_DB       → そのまま使用可
⚠️ AUTO_LLM      → 確認推奨（内容を読んで判断）
🔴 要確認        → 必ずレビューが必要
❓ 推定根拠あり  → 根拠が明記されているので確認しやすい
```

### 実際の出力例（`domains/order_domain.md` 抜粋）

```markdown
<!-- ANNOTATION source:AUTO_LLM confidence:MEDIUM review:RECOMMENDED
reason: LLMがカラム名とサンプル値から生成。意味のずれが生じやすい -->
⚠️ **テーブル説明（要確認）**: 顧客の購入注文を管理するテーブル。
statusで注文の進捗を追跡し、total_amountは税・送料込みの最終金額を保持する。

<!-- ANNOTATION source:AUTO_DB confidence:HIGH review:OK -->
✅ **カラム数**: 13  **主キー**: order_id  **行数（概算）**: 500万

<!-- ANNOTATION source:AUTO_DB confidence:HIGH review:OK -->
✅ **検出された値（status列）**: ['1', '2', '3', '4', '5']
🔴 **コード値の意味**: [インテークフォームに未記入 — 記入してください]
<!-- フォームの column_overrides.enum_mappings.orders.status を記入してください -->

<!-- ANNOTATION source:AUTO_LLM confidence:LOW review:REQUIRED
reason: コード値の意味が不明なままSQL例を生成したため、WHERE条件が誤っている可能性あり -->
🔴 **以下のSQLは status コードの意味が確定するまで使用しないこと**:
```sql
SELECT COUNT(*) FROM orders WHERE status = '3'; -- '3'=shipped の仮定（未確認）
```
```

---

## レビューチェックリスト

エージェントが自動生成するレビューチェックリストのテンプレート。
生成後に `review/checklist.md` として出力されます。

```markdown
# ドキュメントレビューチェックリスト
生成日時: {generated_at}
対象DB: {database_name}
総テーブル数: {table_count}

---

## 🔴 必須レビュー項目（これを確認しないとSQL生成の精度が保証できない）

### ドメイン割り当て
- [ ] orders → 「{推定ドメイン}」への割り当ては正しいか？
- [ ] customers → 「{推定ドメイン}」への割り当ては正しいか？
- [ ] products → 「{推定ドメイン}」への割り当ては正しいか？
（全テーブル分が列挙される）

### コード値マッピング（意味不明なコード値一覧）
- [ ] orders.status: 検出値 = ['1','2','3','4','5'] — 意味を記入
- [ ] products.status_cd: 検出値 = ['A','D','S'] — 意味を記入
- [ ] {table}.{column}: 検出値 = {...} — 意味を記入

### 未解決の曖昧カラム
- [ ] orders.amount: tax込みかtax抜きか？（orders.total_amountとの違いは？）
- [ ] customers.score: 何のスコアか？計算方法は？

### クエリ例のSQL実行確認
- [ ] QE-001: SELECT実行 → 結果は期待通りか？
- [ ] QE-002: SELECT実行 → 結果は期待通りか？
（全クエリ例分が列挙される）

---

## ⚠️ 推奨レビュー項目（時間があれば確認）

### テーブル説明（LLM生成）
- [ ] orders: "顧客の購入注文を管理するテーブル..." → 適切か？
- [ ] customers: "{生成された説明}" → 適切か？
（全テーブル分が列挙される）

### ビジネスルール（`10_business_rules.md`）
- [ ] 売上の定義は正しいか？
- [ ] アクティブ顧客の定義は正しいか？
- [ ] 日付ルールは自社の規則に合っているか？

### JOINパターン（`20_join_patterns.md`）
- [ ] 商品別売上のJOINパスは自社の慣例に合っているか？
- [ ] 顧客分析のJOINパスは正しいか？

---

## ✅ 確認不要項目（AUTO_DBから取得した構造情報）

- テーブル一覧・カラム一覧・データ型
- 主キー・外部キー定義
- サンプル値・DISTINCT値（文字列型の場合）
- 行数概算・NULL率

---

## 承認フォーム

| セクション | レビュー担当者 | 承認日 | 備考 |
|-----------|-------------|--------|------|
| ドメイン割り当て | | | |
| コード値マッピング | | | |
| ビジネスルール集 | | | |
| クエリ例（SQL実行確認） | | | |
| 全体承認 | | | |
```

---

## Phase 2（インテークフォーム生成）でエージェントが出力すること

インテークフォームに加えて、以下の「探索サマリー」を出力します。
人間がフォームを記入する前に、何が分かって何が分からないかを把握できます。

```markdown
# 自動探索サマリー
実行日時: {datetime}

## 取得できた情報
- テーブル数: 34（除外推奨: 3テーブル）
- カラム総数: 287
- FK関係: 28本
- 自動検出した列挙型カラム: 12カラム
- pg_stat_statements: 有効（1,240クエリを分析）
- dbt schema.yml: 検出なし
- 既存カラムコメント: 14カラム（全体の4.9%）

## 自動入力した項目
- ✅ 全テーブル・カラム一覧
- ✅ FK関係（28本）
- ✅ サンプル値（各テーブル5行）
- ✅ 列挙型の値（12カラム）
- ⚠️ テーブル説明（全34テーブル、LLM生成 — 要確認）
- ⚠️ ドメイン推定（6ドメイン、LLM推定 — 要確認）
- ⚠️ クエリ例候補（pg_stat_statementsから15件 — 要確認・要実行検証）

## 人間の記入が必要な項目（フォームの [要記入] 箇所）
- 🔴 コード値マッピング: 4カラム（意味不明なコード）
  → orders.status（'1'-'5'）, products.status_cd（'A','D','S'）, ...
- 🔴 ビジネス指標定義: 全て（スキーマから推定不可）
- 🔴 日付・会計カレンダールール
- 🔴 データ品質の既知の問題
- ⚠️ ドメイン割り当ての確認・修正
- ⚠️ テーブル説明の確認・修正（特に: tmp_*, legacy_*, arch_* プレフィックスのテーブル）

## 推定記入時間
コード値マッピング（4カラム）:  30分
ビジネス指標（5指標想定）:     45分
日付・カレンダー:               15分
ドメイン割り当ての確認:        30分
テーブル説明の確認:            60分
---
合計推定:                      約3時間
```

---

## ドキュメント鮮度管理

生成したドキュメントに有効期限の概念を持たせます。

```yaml
# 各ドキュメントのヘッダに自動付与
metadata:
  generated_at: "2026-02-24T10:00:00Z"
  intake_form_version: "1.2"
  db_schema_hash: "a3f9c2..."   # スキーマのハッシュ。変化を検知するため
  staleness_risk:
    - "新テーブルが追加されたら 00_catalog.md を更新"
    - "status値が追加されたら domains/*.md と 10_business_rules.md を更新"
    - "ビジネスルールが変わったら 10_business_rules.md を更新"
```

スキーマ変更を検知したら、影響を受けるドキュメントと対応するチェックリスト項目を自動でフラグします。
