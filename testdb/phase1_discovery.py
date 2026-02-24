"""
Phase 1: DB自動探索スクリプト
DuckDB（またはPostgreSQL互換）に接続し、以下を収集して
インテークフォームを半自動で生成する。

収集内容:
  - テーブル一覧・カラム一覧・型・NULL制約
  - PK / FK 定義
  - 行数・NULL率
  - 低カーディナリティカラムのDISTINCT値（ENUM候補）
  - 既存コメント（pg_description相当）
  - 命名規則からのドメイン推定・廃止テーブル推定
"""

import duckdb
import json
import re
import os
from datetime import datetime
from collections import defaultdict

DB_PATH = os.path.join(os.path.dirname(__file__), "ecommerce_test.duckdb")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "generated_intake_form.yml")

# 低カーディナリティとみなすDISTINCT値の上限
ENUM_CARDINALITY_THRESHOLD = 20
# 廃止テーブルを示す命名パターン
DEPRECATED_PATTERNS = re.compile(
    r"(old|bak|backup|tmp|temp|archive|arch|legacy|v\d+|_\d{8}|_\d{4})$",
    re.IGNORECASE
)


# ─────────────────────────────────────────────
# Step 1: テーブル・カラム基本情報の取得
# ─────────────────────────────────────────────
def get_tables(con):
    rows = con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'main'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """).fetchall()
    return [r[0] for r in rows]


def get_columns(con, table):
    rows = con.execute(f"""
        SELECT
            column_name,
            data_type,
            is_nullable,
            column_default,
            ordinal_position
        FROM information_schema.columns
        WHERE table_schema = 'main'
          AND table_name = '{table}'
        ORDER BY ordinal_position
    """).fetchall()
    return [
        {
            "name": r[0], "type": r[1], "nullable": r[2] == "YES",
            "default": r[3], "position": r[4]
        }
        for r in rows
    ]


# ─────────────────────────────────────────────
# Step 2: PK / FK の取得
# ─────────────────────────────────────────────
def get_primary_keys(con):
    """全テーブルのPKを返す: {table: [col, ...]}"""
    rows = con.execute("""
        SELECT kcu.table_name, kcu.column_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_name = kcu.constraint_name
         AND tc.table_schema = kcu.table_schema
        WHERE tc.constraint_type = 'PRIMARY KEY'
          AND tc.table_schema = 'main'
        ORDER BY kcu.table_name, kcu.ordinal_position
    """).fetchall()
    pks = defaultdict(list)
    for table, col in rows:
        pks[table].append(col)
    return dict(pks)


def get_foreign_keys(con):
    """全FKを返す: [{from_table, from_col, to_table, to_col}, ...]"""
    rows = con.execute("""
        SELECT
            fk.table_name        AS from_table,
            fk_cols.column_name  AS from_col,
            pk.table_name        AS to_table,
            pk_cols.column_name  AS to_col
        FROM information_schema.referential_constraints rc
        JOIN information_schema.table_constraints fk
          ON rc.constraint_name = fk.constraint_name
        JOIN information_schema.table_constraints pk
          ON rc.unique_constraint_name = pk.constraint_name
        JOIN information_schema.key_column_usage fk_cols
          ON fk.constraint_name = fk_cols.constraint_name
        JOIN information_schema.key_column_usage pk_cols
          ON pk.constraint_name = pk_cols.constraint_name
         AND fk_cols.ordinal_position = pk_cols.ordinal_position
        ORDER BY fk.table_name, fk_cols.ordinal_position
    """).fetchall()
    return [
        {"from_table": r[0], "from_col": r[1], "to_table": r[2], "to_col": r[3]}
        for r in rows
    ]


# ─────────────────────────────────────────────
# Step 3: 行数・NULL率の取得
# ─────────────────────────────────────────────
def get_row_count(con, table):
    return con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def get_null_rates(con, table, columns):
    """NULL率が高いカラムだけ返す（>20%）"""
    total = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    if total == 0:
        return {}
    null_rates = {}
    for col in columns:
        if col["nullable"]:
            null_count = con.execute(
                f"SELECT COUNT(*) FROM {table} WHERE {col['name']} IS NULL"
            ).fetchone()[0]
            rate = null_count / total
            if rate > 0.2:
                null_rates[col["name"]] = round(rate * 100, 1)
    return null_rates


# ─────────────────────────────────────────────
# Step 4: ENUM候補（低カーディナリティカラム）の検出
# ─────────────────────────────────────────────
def detect_enums(con, table, columns, row_count):
    """
    低カーディナリティカラムのDISTINCT値を取得する。
    対象: 文字列型 or SMALLINT で distinct <= ENUM_CARDINALITY_THRESHOLD
    """
    if row_count == 0:
        return {}

    enum_candidates = {}
    for col in columns:
        col_type = col["type"].upper()
        # 文字列型またはSMALLINT/TINYINT
        if not any(t in col_type for t in ["VARCHAR", "CHAR", "TEXT", "SMALLINT", "TINYINT", "BOOLEAN"]):
            continue
        # 主キーはスキップ
        if col["name"].endswith("_id") and not any(
            t in col_type for t in ["VARCHAR", "CHAR"]
        ):
            continue

        try:
            distinct_count = con.execute(
                f"SELECT COUNT(DISTINCT {col['name']}) FROM {table}"
            ).fetchone()[0]
            if 2 <= distinct_count <= ENUM_CARDINALITY_THRESHOLD:
                values = con.execute(
                    f"SELECT DISTINCT {col['name']} FROM {table} "
                    f"WHERE {col['name']} IS NOT NULL ORDER BY 1"
                ).fetchall()
                enum_candidates[col["name"]] = {
                    "distinct_count": distinct_count,
                    "values": [str(v[0]) for v in values],
                    "type": col["type"],
                }
        except Exception:
            pass
    return enum_candidates


# ─────────────────────────────────────────────
# Step 5: 既存コメントの取得（DuckDB）
# ─────────────────────────────────────────────
def get_comments(con, table):
    """
    DuckDB の duckdb_tables() / duckdb_columns() からコメントを取得する
    """
    comments = {"table": None, "columns": {}}

    # テーブルコメント
    try:
        r = con.execute(f"""
            SELECT comment FROM duckdb_tables()
            WHERE schema_name = 'main' AND table_name = '{table}'
        """).fetchone()
        if r and r[0]:
            comments["table"] = r[0]
    except Exception:
        pass

    # カラムコメント
    try:
        rows = con.execute(f"""
            SELECT column_name, comment FROM duckdb_columns()
            WHERE schema_name = 'main' AND table_name = '{table}'
              AND comment IS NOT NULL
        """).fetchall()
        for col_name, comment in rows:
            if comment:
                comments["columns"][col_name] = comment
    except Exception:
        pass

    return comments


# ─────────────────────────────────────────────
# Step 6: サンプル行の取得
# ─────────────────────────────────────────────
def get_sample_rows(con, table, n=3):
    try:
        rows = con.execute(f"SELECT * FROM {table} LIMIT {n}").fetchall()
        cols = [desc[0] for desc in con.description]
        return {"columns": cols, "rows": [list(r) for r in rows]}
    except Exception:
        return {"columns": [], "rows": []}


# ─────────────────────────────────────────────
# Step 7: ドメイン推定（命名規則 + FK中心性）
# ─────────────────────────────────────────────
DOMAIN_PATTERNS = {
    "注文": ["order", "item", "return"],
    "顧客": ["customer", "cust", "user", "member", "address", "segment"],
    "商品": ["product", "category", "variant", "tag"],
    "在庫": ["inventory", "warehouse", "stock"],
    "配送": ["shipment", "carrier", "delivery"],
    "マーケティング": ["campaign", "coupon", "promotion", "marketing"],
    "スタッフ": ["staff", "employee", "admin"],
    "レビュー": ["review", "rating", "feedback"],
}


def infer_domain(table_name):
    t = table_name.lower()
    for domain, patterns in DOMAIN_PATTERNS.items():
        if any(p in t for p in patterns):
            return domain
    return "不明"


def is_likely_deprecated(table_name):
    return bool(DEPRECATED_PATTERNS.search(table_name.lower()))


# ─────────────────────────────────────────────
# Step 8: YAML形式でインテークフォームを生成
# ─────────────────────────────────────────────
def generate_intake_form(discovery_result):
    """探索結果からインテークフォームのYAMLテキストを生成する"""
    dr = discovery_result
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        "# ============================================================",
        "# Text-to-SQL ドキュメント生成エージェント インテークフォーム",
        f"# 自動生成日時: {now}",
        f"# 対象DB: {dr['db_name']}",
        "# ============================================================",
        "#",
        "# [自動生成: 確認済み] DBから機械的に取得。基本的に正確",
        "# [自動生成: 要確認]   LLMが推定。誤りやすいので必ず確認",
        "# [要記入]             人間が記入しないと空欄になる",
        "#",
        "",
        "# ----------------------------------------------------------",
        "# セクション 1: 接続情報",
        "# ----------------------------------------------------------",
        "connection:",
        f"  dialect: duckdb            # [自動生成: 確認済み]",
        f"  database_name: {dr['db_name']}",
        "  description: \"[要記入]\"    # このDBが何のシステムか",
        "  primary_timezone: \"[要記入]\"  # UTC / Asia/Tokyo",
        "",
    ]

    # ─── テーブル一覧 ───
    lines += [
        "# ----------------------------------------------------------",
        "# セクション 2: 対象テーブル",
        "# ----------------------------------------------------------",
        "tables:",
    ]
    for t in dr["tables"]:
        deprecated = is_likely_deprecated(t["name"])
        inferred_domain = infer_domain(t["name"])
        comment = t["comments"]["table"]
        review_tag = "[自動生成: 確認済み]" if comment else "[自動生成: 要確認]"
        desc = comment if comment else f"（LLM推定）{t['name']}テーブル。要確認"

        lines += [
            f"  - name: \"{t['name']}\"",
            f"    row_count: {t['row_count']}                  # [自動生成: 確認済み]",
            f"    status: \"{'deprecated_candidate' if deprecated else 'active'}\"  # [要記入] active / deprecated / internal-only",
            f"    domain: \"{inferred_domain}\"                  # {review_tag}",
            f"    description: \"{desc}\"",
            f"    exclude: {'true  # 廃止候補（命名規則から推定）' if deprecated else 'false'}",
        ]
        if t["pk"]:
            lines.append(f"    primary_key: {json.dumps(t['pk'], ensure_ascii=False)}")
        lines.append("")

    # ─── ドメイン定義 ───
    domain_table_map = defaultdict(list)
    for t in dr["tables"]:
        domain = infer_domain(t["name"])
        domain_table_map[domain].append(t["name"])

    lines += [
        "# ----------------------------------------------------------",
        "# セクション 3: ドメイン定義",
        "# ----------------------------------------------------------",
        "# [自動生成: 要確認] 命名規則から推定。実際の組織構造に合わせて修正してください",
        "domains:",
    ]
    for domain, tables in sorted(domain_table_map.items()):
        lines += [
            f"  - name: \"{domain}\"",
            f"    tables_inferred: {json.dumps(tables, ensure_ascii=False)}  # [自動生成: 要確認]",
            f"    tables_actual: \"[要記入]\"   # 実際のリストをここに（不要なら削除）",
            f"    description: \"[要記入]\"",
            "",
        ]

    # ─── FK関係 ───
    lines += [
        "# ----------------------------------------------------------",
        "# セクション 4: FK関係（参照のみ、修正不要）",
        "# ----------------------------------------------------------",
        "# [自動生成: 確認済み]",
        "foreign_keys:",
    ]
    for fk in dr["foreign_keys"]:
        lines.append(
            f"  - \"{fk['from_table']}.{fk['from_col']} -> {fk['to_table']}.{fk['to_col']}\""
        )
    lines.append("")

    # ─── ENUM候補 ───
    lines += [
        "# ----------------------------------------------------------",
        "# セクション 5: コード値マッピング（最優先で記入）",
        "# ----------------------------------------------------------",
        "# エージェントが低カーディナリティカラムを自動検出しました。",
        "# 意味不明なコード値には label_mapping を記入してください。",
        "column_overrides:",
        "  enum_mappings:",
    ]
    for t in dr["tables"]:
        for col_name, info in t["enums"].items():
            col_comment = t["comments"]["columns"].get(col_name, "")
            if col_comment:
                review_tag = "# [自動生成: 確認済み] コメントあり"
                label_note = f"# コメント: {col_comment}"
            else:
                review_tag = "# [要記入] ← コード値の意味が不明"
                label_note = "# コメントなし。意味を記入してください"

            lines += [
                f"    - table: \"{t['name']}\"",
                f"      column: \"{col_name}\"",
                f"      type: \"{info['type']}\"",
                f"      auto_detected_values: {json.dumps(info['values'])}  # [自動生成: 確認済み]",
                f"      {label_note}",
            ]
            if col_comment:
                lines.append(f"      label_mapping: \"確認済み（コメントより）\"  {review_tag}")
            else:
                lines.append(f"      label_mapping: \"[要記入]\"  {review_tag}")
            lines.append("")

    # ─── ビジネス指標 ───
    lines += [
        "# ----------------------------------------------------------",
        "# セクション 6: ビジネス指標定義（全て [要記入]）",
        "# ----------------------------------------------------------",
        "business_metrics:",
        "  - name: \"売上（Revenue）\"",
        "    sql_definition: \"[要記入]\"",
        "    notes: \"\"",
        "  - name: \"アクティブ顧客\"",
        "    sql_definition: \"[要記入]\"",
        "    notes: \"\"",
        "  - name: \"[要記入]\"",
        "    sql_definition: \"[要記入]\"",
        "    notes: \"\"",
        "",
        "# ----------------------------------------------------------",
        "# セクション 7: 同義語・用語マッピング",
        "# ----------------------------------------------------------",
        "synonyms:",
    ]
    # FKから自動推定できる同義語候補を生成
    table_names = [t["name"] for t in dr["tables"]]
    lines += [
        f"  # [自動生成: 要確認] テーブル名から推定",
        f"  - user_term: \"[要記入]\"",
        f"    maps_to: \"[要記入]\"",
        "",
        "# ----------------------------------------------------------",
        "# セクション 8: 日付・カレンダールール",
        "# ----------------------------------------------------------",
        "calendar_rules:",
        "  fiscal_year_start_month: \"[要記入]\"   # 例: 4（4月始まり）",
        "  week_start_day: \"[要記入]\"",
        "  relative_date_terms:",
        "    \"直近 / 最近\": \"[要記入]\"   # 例: 過去7日間",
        "    \"先月\": \"[要記入]\"",
        "    \"今月\": \"[要記入]\"",
        "",
        "# ----------------------------------------------------------",
        "# セクション 9: データ品質の既知の問題",
        "# ----------------------------------------------------------",
        "data_quality_notes:",
        "  - \"[要記入]\"",
        "",
        "# ----------------------------------------------------------",
        "# セクション 10: 代表的な質問例",
        "# ----------------------------------------------------------",
        "example_questions:",
        "  - question: \"[要記入]\"",
        "    source: \"human\"",
        "  - question: \"[要記入]\"",
        "    source: \"human\"",
    ]

    return "\n".join(lines)


# ─────────────────────────────────────────────
# メイン実行
# ─────────────────────────────────────────────
def run_discovery():
    print(f"🔍 Connecting to {DB_PATH}")
    con = duckdb.connect(DB_PATH, read_only=True)

    tables = get_tables(con)
    pks = get_primary_keys(con)
    fks = get_foreign_keys(con)

    print(f"   Found {len(tables)} tables, {len(fks)} foreign keys")

    table_data = []
    for table in tables:
        cols = get_columns(con, table)
        row_count = get_row_count(con, table)
        null_rates = get_null_rates(con, table, cols)
        enums = detect_enums(con, table, cols, row_count)
        comments = get_comments(con, table)
        sample = get_sample_rows(con, table)

        table_data.append({
            "name": table,
            "columns": cols,
            "row_count": row_count,
            "null_rates": null_rates,
            "enums": enums,
            "comments": comments,
            "sample": sample,
            "pk": pks.get(table, []),
        })

        enum_str = f" ({len(enums)} enum candidates)" if enums else ""
        comment_str = "✅" if comments["table"] else "⚠️"
        print(f"   {comment_str} {table:35s} {row_count:5d} rows{enum_str}")

    con.close()

    # 探索サマリーを表示
    tables_with_comments = sum(1 for t in table_data if t["comments"]["table"])
    total_enums = sum(len(t["enums"]) for t in table_data)
    deprecated_candidates = [t["name"] for t in table_data if is_likely_deprecated(t["name"])]

    print(f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 探索サマリー
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
テーブル数          : {len(tables)}
うちコメントあり    : {tables_with_comments}/{len(tables)} ({tables_with_comments*100//len(tables)}%)
FK関係             : {len(fks)}本
ENUM候補カラム      : {total_enums}カラム（コード値マッピング要確認）
廃止候補テーブル    : {deprecated_candidates if deprecated_candidates else "なし"}

✅ 自動入力できた項目
   - テーブル・カラム一覧、型、NULL制約
   - PK / FK 定義 ({len(fks)}本)
   - サンプル値（各テーブル3行）
   - ENUM値 ({total_enums}カラム)
   - 既存コメント ({tables_with_comments}テーブル)

⚠️ 人間の確認・記入が必要な項目
   🔴 コード値の意味（コメントなしのENUM）: {sum(1 for t in table_data for col, info in t['enums'].items() if not t['comments']['columns'].get(col))}カラム
   🔴 ビジネス指標定義（スキーマから推定不可）
   🔴 日付・カレンダールール
   ⚠️  ドメイン割り当ての確認・修正
   ⚠️  廃止テーブルの確認: {deprecated_candidates}

推定記入時間: 約2〜3時間
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━""")

    # インテークフォームを生成
    form = generate_intake_form({
        "db_name": "ecommerce_test",
        "tables": table_data,
        "foreign_keys": fks,
    })

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(form)

    print(f"\n📝 インテークフォームを生成しました: {OUTPUT_PATH}")
    print("   [要記入] と [自動生成: 要確認] の箇所を確認・記入してください。\n")

    return table_data, fks


if __name__ == "__main__":
    run_discovery()
