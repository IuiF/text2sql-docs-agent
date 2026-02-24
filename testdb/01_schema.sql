-- ============================================================
-- Text-to-SQL テスト用 中規模ECサイトDB（25テーブル）
-- 意図的なトリッキー要素を含む（エージェントのテスト用）
-- ============================================================

-- pg_stat_statements を有効化
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- ============================================================
-- ドメイン1: 顧客（5テーブル）
-- ============================================================

CREATE TABLE customers (
    customer_id     SERIAL PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    first_name      VARCHAR(50)  NOT NULL,
    last_name       VARCHAR(50)  NOT NULL,
    -- トリッキー要素1: 数値コード（1=basic, 2=silver, 3=gold, 4=platinum）
    tier_cd         SMALLINT     NOT NULL DEFAULT 1,
    -- トリッキー要素2: 曖昧なカラム名（lifetime valueなのかスコアなのか不明）
    ltv_amt         NUMERIC(12,2) DEFAULT 0,
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE customers IS '顧客アカウント情報';
COMMENT ON COLUMN customers.tier_cd IS '会員ランク: 1=basic, 2=silver, 3=gold, 4=platinum';
-- ltv_amt には意図的にコメントなし（エージェントが推定する必要あり）

CREATE TABLE customer_addresses (
    address_id      SERIAL PRIMARY KEY,
    customer_id     INT          NOT NULL REFERENCES customers(customer_id),
    addr_type       SMALLINT     NOT NULL DEFAULT 1,  -- トリッキー: 1=shipping, 2=billing, 3=both
    postal_code     VARCHAR(10)  NOT NULL,
    prefecture      VARCHAR(20)  NOT NULL,
    city            VARCHAR(50)  NOT NULL,
    address_line1   VARCHAR(100) NOT NULL,
    address_line2   VARCHAR(100),
    is_default      BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE customer_addresses IS '顧客の配送先・請求先住所';

CREATE TABLE customer_segments (
    segment_id      SERIAL PRIMARY KEY,
    segment_name    VARCHAR(50)  NOT NULL UNIQUE,
    description     TEXT,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE customer_segments IS '顧客セグメント定義（マーケティング分類）';

CREATE TABLE segment_members (
    segment_id      INT          NOT NULL REFERENCES customer_segments(segment_id),
    customer_id     INT          NOT NULL REFERENCES customers(customer_id),
    added_at        TIMESTAMP    NOT NULL DEFAULT NOW(),
    PRIMARY KEY (segment_id, customer_id)
);
COMMENT ON TABLE segment_members IS 'セグメントと顧客の中間テーブル';

-- トリッキー要素3: 廃止予定テーブル（コメントなし・古い命名規則）
CREATE TABLE cust_master_old (
    cust_no         VARCHAR(20)  PRIMARY KEY,
    cust_nm         VARCHAR(100),
    reg_dt          DATE,
    flg             CHAR(1)      -- Y/N だが意味不明
);
-- コメントなし、古い命名規則

-- ============================================================
-- ドメイン2: 商品（5テーブル）
-- ============================================================

CREATE TABLE categories (
    category_id     SERIAL PRIMARY KEY,
    category_name   VARCHAR(50)  NOT NULL,
    parent_id       INT          REFERENCES categories(category_id),
    display_order   INT          NOT NULL DEFAULT 0,
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE categories IS '商品カテゴリ（親子構造で階層管理）';

CREATE TABLE products (
    product_id      SERIAL PRIMARY KEY,
    sku             VARCHAR(50)  NOT NULL UNIQUE,
    product_name    VARCHAR(200) NOT NULL,
    category_id     INT          NOT NULL REFERENCES categories(category_id),
    -- トリッキー要素4: 数値ステータス（0=draft, 1=active, 2=discontinued, 3=archived）
    prd_status      SMALLINT     NOT NULL DEFAULT 0,
    description     TEXT,
    weight_g        INT,                -- 重量（グラム）
    is_digital      BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE products IS '商品マスタ';
COMMENT ON COLUMN products.prd_status IS '商品ステータス: 0=draft, 1=active, 2=discontinued, 3=archived';

CREATE TABLE product_variants (
    variant_id      SERIAL PRIMARY KEY,
    product_id      INT          NOT NULL REFERENCES products(product_id),
    variant_name    VARCHAR(100) NOT NULL,  -- 例: "赤/Lサイズ"
    barcode         VARCHAR(50),
    -- トリッキー要素5: 曖昧なprice系カラムが複数ある
    base_price      NUMERIC(10,2) NOT NULL,
    sale_price      NUMERIC(10,2),          -- NULLはセールなし
    cost_price      NUMERIC(10,2),          -- 原価（分析用、一般SELECTには使わない）
    stock_qty       INT          NOT NULL DEFAULT 0
);
COMMENT ON TABLE product_variants IS '商品バリエーション（色・サイズなど）';
COMMENT ON COLUMN product_variants.sale_price IS 'セール価格。NULLの場合はbase_priceが適用される';

CREATE TABLE product_tags (
    tag_id          SERIAL PRIMARY KEY,
    tag_name        VARCHAR(50)  NOT NULL UNIQUE
);

CREATE TABLE product_tag_map (
    product_id      INT          NOT NULL REFERENCES products(product_id),
    tag_id          INT          NOT NULL REFERENCES product_tags(tag_id),
    PRIMARY KEY (product_id, tag_id)
);
COMMENT ON TABLE product_tag_map IS '商品とタグの中間テーブル';

-- ============================================================
-- ドメイン3: 注文（6テーブル）
-- ============================================================

CREATE TABLE orders (
    order_id        SERIAL PRIMARY KEY,
    customer_id     INT          NOT NULL REFERENCES customers(customer_id),
    -- トリッキー要素6: 数値ステータス（1-6）+ カラム名がただの"status"
    status          SMALLINT     NOT NULL DEFAULT 1,
    order_date      DATE         NOT NULL DEFAULT CURRENT_DATE,
    -- トリッキー要素7: amount系カラムが3つ（どれを"売上"に使うか不明）
    subtotal_amt    NUMERIC(10,2) NOT NULL,
    discount_amt    NUMERIC(10,2) NOT NULL DEFAULT 0,
    tax_amt         NUMERIC(10,2) NOT NULL DEFAULT 0,
    shipping_amt    NUMERIC(10,2) NOT NULL DEFAULT 0,
    total_amt       NUMERIC(10,2) NOT NULL,  -- = subtotal - discount + tax + shipping
    coupon_code     VARCHAR(30),
    dt              VARCHAR(8)   NOT NULL,   -- パーティションキー（YYYYMMDD）
    channel         VARCHAR(20)  NOT NULL DEFAULT 'WEB',  -- WEB/IOS/ANDROID/API
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE orders IS '購入注文。チェックアウト完了時に作成';
COMMENT ON COLUMN orders.status IS '注文ステータス: 1=pending, 2=confirmed, 3=processing, 4=shipped, 5=delivered, 6=cancelled';
COMMENT ON COLUMN orders.dt IS 'パーティションキー（YYYYMMDD形式）。全クエリのWHERE句に必須';
COMMENT ON COLUMN orders.total_amt IS 'subtotal_amt - discount_amt + tax_amt + shipping_amt';

CREATE TABLE order_items (
    item_id         SERIAL PRIMARY KEY,
    order_id        INT          NOT NULL REFERENCES orders(order_id),
    variant_id      INT          NOT NULL REFERENCES product_variants(variant_id),
    qty             INT          NOT NULL CHECK (qty > 0),
    unit_price      NUMERIC(10,2) NOT NULL,  -- 注文時の価格（現在価格と異なる場合あり）
    discount_rate   NUMERIC(5,2) NOT NULL DEFAULT 0,  -- 0.00-100.00（%）
    line_total      NUMERIC(10,2) NOT NULL   -- = qty * unit_price * (1 - discount_rate/100)
);
COMMENT ON TABLE order_items IS '注文明細。1注文に複数行';
COMMENT ON COLUMN order_items.unit_price IS '注文確定時の単価。product_variants.base_priceとは一致しない場合がある';

CREATE TABLE order_status_history (
    history_id      SERIAL PRIMARY KEY,
    order_id        INT          NOT NULL REFERENCES orders(order_id),
    from_status     SMALLINT,
    to_status       SMALLINT     NOT NULL,
    changed_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    changed_by      INT,                    -- staff_id（NULLはシステム自動変更）
    note            TEXT
);
COMMENT ON TABLE order_status_history IS '注文ステータスの変更履歴';

CREATE TABLE returns (
    return_id       SERIAL PRIMARY KEY,
    order_id        INT          NOT NULL REFERENCES orders(order_id),
    -- トリッキー要素8: アルファ数値混合コード
    reason_cd       VARCHAR(10)  NOT NULL,  -- 'DEF','WI','NAD','COM','DIT'
    ret_status      SMALLINT     NOT NULL DEFAULT 1,  -- 1=requested, 2=approved, 3=rejected, 4=completed
    refund_amt      NUMERIC(10,2),
    requested_at    TIMESTAMP    NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMP
);
COMMENT ON TABLE returns IS '返品・返金リクエスト';
COMMENT ON COLUMN returns.reason_cd IS '返品理由: DEF=defective, WI=wrong_item, NAD=not_as_described, COM=change_of_mind, DIT=damaged_in_transit';

CREATE TABLE return_items (
    return_id       INT          NOT NULL REFERENCES returns(return_id),
    item_id         INT          NOT NULL REFERENCES order_items(item_id),
    qty_returned    INT          NOT NULL CHECK (qty_returned > 0),
    PRIMARY KEY (return_id, item_id)
);

-- トリッキー要素9: 運用中のクエリログ的テーブル（ただし非常に大きい）
CREATE TABLE order_events (
    event_id        BIGSERIAL    PRIMARY KEY,
    order_id        INT          NOT NULL,
    event_type      VARCHAR(30)  NOT NULL,
    payload         JSONB,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE order_events IS 'Webhookイベントログ。分析用途では使用非推奨（high cardinality）';

-- ============================================================
-- ドメイン4: 在庫（3テーブル）
-- ============================================================

CREATE TABLE warehouses (
    warehouse_id    SERIAL PRIMARY KEY,
    warehouse_name  VARCHAR(100) NOT NULL,
    -- トリッキー要素10: 地域コード（JP-EAST/JP-WEST/JP-NORTH/OVERSEAS）
    region_cd       VARCHAR(20)  NOT NULL,
    address         TEXT,
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE warehouses IS '倉庫マスタ';

CREATE TABLE inventory (
    inventory_id    SERIAL PRIMARY KEY,
    variant_id      INT          NOT NULL REFERENCES product_variants(variant_id),
    warehouse_id    INT          NOT NULL REFERENCES warehouses(warehouse_id),
    qty_on_hand     INT          NOT NULL DEFAULT 0,   -- 現在庫数
    qty_reserved    INT          NOT NULL DEFAULT 0,   -- 受注引当済み
    qty_available   INT GENERATED ALWAYS AS (qty_on_hand - qty_reserved) STORED,
    snapshot_date   DATE         NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE (variant_id, warehouse_id, snapshot_date)
);
COMMENT ON TABLE inventory IS '在庫スナップショット（日次）。最新は snapshot_date = CURRENT_DATE';
COMMENT ON COLUMN inventory.qty_available IS '引当後の実際の出荷可能数 = qty_on_hand - qty_reserved';

CREATE TABLE inventory_transactions (
    txn_id          SERIAL PRIMARY KEY,
    variant_id      INT          NOT NULL REFERENCES product_variants(variant_id),
    warehouse_id    INT          NOT NULL REFERENCES warehouses(warehouse_id),
    txn_type        VARCHAR(20)  NOT NULL,  -- 'IN','OUT','ADJUST','TRANSFER'
    qty_delta       INT          NOT NULL,  -- 正=入庫、負=出庫
    ref_order_id    INT,                    -- 出庫の場合のorder_id
    txn_at          TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE inventory_transactions IS '在庫変動トランザクション';

-- ============================================================
-- ドメイン5: 配送（3テーブル）
-- ============================================================

CREATE TABLE carriers (
    carrier_id      SERIAL PRIMARY KEY,
    carrier_name    VARCHAR(50)  NOT NULL,
    carrier_code    VARCHAR(10)  NOT NULL UNIQUE
);
COMMENT ON TABLE carriers IS '運送会社マスタ';

CREATE TABLE shipments (
    shipment_id     SERIAL PRIMARY KEY,
    order_id        INT          NOT NULL REFERENCES orders(order_id),
    carrier_id      INT          REFERENCES carriers(carrier_id),
    tracking_no     VARCHAR(50),
    shipped_at      TIMESTAMP,
    estimated_delivery DATE,
    delivered_at    TIMESTAMP,
    -- トリッキー要素11: 数値ステータス
    shp_status      SMALLINT     NOT NULL DEFAULT 1,  -- 1=preparing, 2=shipped, 3=delivered, 4=failed
    dt              VARCHAR(8)   NOT NULL   -- パーティションキー
);
COMMENT ON TABLE shipments IS '出荷情報。1注文に複数荷口が発生する場合あり';

CREATE TABLE delivery_failures (
    failure_id      SERIAL PRIMARY KEY,
    shipment_id     INT          NOT NULL REFERENCES shipments(shipment_id),
    failure_reason  VARCHAR(100),
    failed_at       TIMESTAMP    NOT NULL DEFAULT NOW(),
    retry_scheduled_at TIMESTAMP
);
COMMENT ON TABLE delivery_failures IS '配送失敗・再配送記録';

-- ============================================================
-- ドメイン6: マーケティング（3テーブル）
-- ============================================================

CREATE TABLE campaigns (
    campaign_id     SERIAL PRIMARY KEY,
    campaign_name   VARCHAR(100) NOT NULL,
    -- トリッキー要素12: アルファコード（B=banner, E=email, S=sns, P=push）
    campaign_type   CHAR(1)      NOT NULL,
    starts_at       TIMESTAMP    NOT NULL,
    ends_at         TIMESTAMP    NOT NULL,
    budget_amt      NUMERIC(12,2),
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE
);
-- コメントなし（意図的）

CREATE TABLE coupons (
    coupon_id       SERIAL PRIMARY KEY,
    coupon_code     VARCHAR(30)  NOT NULL UNIQUE,
    campaign_id     INT          REFERENCES campaigns(campaign_id),
    -- トリッキー要素13: discount_typeが数値
    discount_type   SMALLINT     NOT NULL,  -- 1=fixed_amount, 2=percentage, 3=free_shipping
    discount_value  NUMERIC(10,2) NOT NULL,
    min_order_amt   NUMERIC(10,2) DEFAULT 0,
    max_uses        INT,
    used_count      INT          NOT NULL DEFAULT 0,
    expires_at      TIMESTAMP,
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE coupons IS 'クーポン定義';

CREATE TABLE coupon_usage (
    usage_id        SERIAL PRIMARY KEY,
    coupon_id       INT          NOT NULL REFERENCES coupons(coupon_id),
    order_id        INT          NOT NULL REFERENCES orders(order_id),
    customer_id     INT          NOT NULL REFERENCES customers(customer_id),
    used_at         TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (coupon_id, order_id)
);
COMMENT ON TABLE coupon_usage IS 'クーポン使用履歴';

-- ============================================================
-- 共通テーブル（横断）
-- ============================================================

CREATE TABLE staff (
    staff_id        SERIAL PRIMARY KEY,
    staff_name      VARCHAR(100) NOT NULL,
    dept            VARCHAR(50),
    role_cd         SMALLINT     NOT NULL DEFAULT 1,  -- 1=cs, 2=ops, 3=manager, 99=admin
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE staff IS 'スタッフマスタ（顧客対応・在庫管理）';

CREATE TABLE reviews (
    review_id       SERIAL PRIMARY KEY,
    product_id      INT          NOT NULL REFERENCES products(product_id),
    customer_id     INT          NOT NULL REFERENCES customers(customer_id),
    order_id        INT          REFERENCES orders(order_id),
    rating          SMALLINT     NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment         TEXT,
    -- トリッキー要素14: 承認ワークフロー系の数値コード
    mod_status      SMALLINT     NOT NULL DEFAULT 0,  -- 0=pending, 1=approved, 2=rejected
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE reviews IS '商品レビュー（表示前にmod_statusで承認フロー）';

-- ============================================================
-- インデックス（よく使われるカラムのヒント）
-- ============================================================
CREATE INDEX idx_orders_customer    ON orders(customer_id);
CREATE INDEX idx_orders_date        ON orders(order_date);
CREATE INDEX idx_orders_dt          ON orders(dt);
CREATE INDEX idx_orders_status      ON orders(status);
CREATE INDEX idx_order_items_order  ON order_items(order_id);
CREATE INDEX idx_order_items_variant ON order_items(variant_id);
CREATE INDEX idx_inventory_date     ON inventory(snapshot_date);
CREATE INDEX idx_inventory_variant  ON inventory(variant_id, warehouse_id);
CREATE INDEX idx_shipments_order    ON shipments(order_id);
CREATE INDEX idx_shipments_dt       ON shipments(dt);
CREATE INDEX idx_coupon_usage_order ON coupon_usage(order_id);
CREATE INDEX idx_reviews_product    ON reviews(product_id);
