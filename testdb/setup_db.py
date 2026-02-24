"""
テスト用DBセットアップ（DuckDB）
25テーブルのECサイトスキーマ + シードデータを作成する
"""
import duckdb
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "ecommerce_test.duckdb")

SCHEMA_SQL = """
-- ============================================================
-- ドメイン1: 顧客（5テーブル）
-- ============================================================

CREATE TABLE customers (
    customer_id  INTEGER PRIMARY KEY,
    email        VARCHAR(255) UNIQUE NOT NULL,
    first_name   VARCHAR(50)  NOT NULL,
    last_name    VARCHAR(50)  NOT NULL,
    tier_cd      SMALLINT     NOT NULL DEFAULT 1,
    ltv_amt      DECIMAL(12,2) DEFAULT 0,
    is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE  customers         IS '顧客アカウント情報';
COMMENT ON COLUMN customers.tier_cd IS '会員ランク: 1=basic, 2=silver, 3=gold, 4=platinum';

CREATE TABLE customer_addresses (
    address_id   INTEGER PRIMARY KEY,
    customer_id  INTEGER      NOT NULL REFERENCES customers(customer_id),
    addr_type    SMALLINT     NOT NULL DEFAULT 1,
    postal_code  VARCHAR(10)  NOT NULL,
    prefecture   VARCHAR(20)  NOT NULL,
    city         VARCHAR(50)  NOT NULL,
    address_line1 VARCHAR(100) NOT NULL,
    address_line2 VARCHAR(100),
    is_default   BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE customer_addresses IS '顧客の配送先・請求先住所';

CREATE TABLE customer_segments (
    segment_id   INTEGER PRIMARY KEY,
    segment_name VARCHAR(50)  NOT NULL UNIQUE,
    description  VARCHAR,
    created_at   TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE customer_segments IS '顧客セグメント定義（マーケティング分類）';

CREATE TABLE segment_members (
    segment_id   INTEGER      NOT NULL REFERENCES customer_segments(segment_id),
    customer_id  INTEGER      NOT NULL REFERENCES customers(customer_id),
    added_at     TIMESTAMP    NOT NULL DEFAULT NOW(),
    PRIMARY KEY (segment_id, customer_id)
);
COMMENT ON TABLE segment_members IS 'セグメントと顧客の中間テーブル';

-- 廃止予定テーブル（意図的にコメントなし・古い命名規則）
CREATE TABLE cust_master_old (
    cust_no  VARCHAR(20) PRIMARY KEY,
    cust_nm  VARCHAR(100),
    reg_dt   DATE,
    flg      CHAR(1)
);

-- ============================================================
-- ドメイン2: 商品（5テーブル）
-- ============================================================

CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY,
    category_name VARCHAR(50)  NOT NULL,
    parent_id     INTEGER      REFERENCES categories(category_id),
    display_order INTEGER      NOT NULL DEFAULT 0,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE categories IS '商品カテゴリ（親子構造で階層管理）';

CREATE TABLE products (
    product_id   INTEGER PRIMARY KEY,
    sku          VARCHAR(50)  NOT NULL UNIQUE,
    product_name VARCHAR(200) NOT NULL,
    category_id  INTEGER      NOT NULL REFERENCES categories(category_id),
    prd_status   SMALLINT     NOT NULL DEFAULT 0,
    description  VARCHAR,
    weight_g     INTEGER,
    is_digital   BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE  products            IS '商品マスタ';
COMMENT ON COLUMN products.prd_status IS '商品ステータス: 0=draft, 1=active, 2=discontinued, 3=archived';

CREATE TABLE product_variants (
    variant_id   INTEGER PRIMARY KEY,
    product_id   INTEGER      NOT NULL REFERENCES products(product_id),
    variant_name VARCHAR(100) NOT NULL,
    barcode      VARCHAR(50),
    base_price   DECIMAL(10,2) NOT NULL,
    sale_price   DECIMAL(10,2),
    cost_price   DECIMAL(10,2),
    stock_qty    INTEGER      NOT NULL DEFAULT 0
);
COMMENT ON TABLE  product_variants            IS '商品バリエーション（色・サイズなど）';
COMMENT ON COLUMN product_variants.sale_price IS 'セール価格。NULLの場合はbase_priceが適用される';

CREATE TABLE product_tags (
    tag_id   INTEGER PRIMARY KEY,
    tag_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE product_tag_map (
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    tag_id     INTEGER NOT NULL REFERENCES product_tags(tag_id),
    PRIMARY KEY (product_id, tag_id)
);
COMMENT ON TABLE product_tag_map IS '商品とタグの中間テーブル';

-- ============================================================
-- ドメイン3: 注文（6テーブル）
-- ============================================================

CREATE TABLE orders (
    order_id      INTEGER PRIMARY KEY,
    customer_id   INTEGER      NOT NULL REFERENCES customers(customer_id),
    status        SMALLINT     NOT NULL DEFAULT 1,
    order_date    DATE         NOT NULL DEFAULT CURRENT_DATE,
    subtotal_amt  DECIMAL(10,2) NOT NULL,
    discount_amt  DECIMAL(10,2) NOT NULL DEFAULT 0,
    tax_amt       DECIMAL(10,2) NOT NULL DEFAULT 0,
    shipping_amt  DECIMAL(10,2) NOT NULL DEFAULT 0,
    total_amt     DECIMAL(10,2) NOT NULL,
    coupon_code   VARCHAR(30),
    dt            VARCHAR(8)   NOT NULL,
    channel       VARCHAR(20)  NOT NULL DEFAULT 'WEB',
    created_at    TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE  orders            IS '購入注文。チェックアウト完了時に作成';
COMMENT ON COLUMN orders.status     IS '注文ステータス: 1=pending, 2=confirmed, 3=processing, 4=shipped, 5=delivered, 6=cancelled';
COMMENT ON COLUMN orders.dt         IS 'パーティションキー（YYYYMMDD形式）。全クエリのWHERE句に必須';
COMMENT ON COLUMN orders.total_amt  IS 'subtotal_amt - discount_amt + tax_amt + shipping_amt';

CREATE TABLE order_items (
    item_id       INTEGER PRIMARY KEY,
    order_id      INTEGER      NOT NULL REFERENCES orders(order_id),
    variant_id    INTEGER      NOT NULL REFERENCES product_variants(variant_id),
    qty           INTEGER      NOT NULL CHECK (qty > 0),
    unit_price    DECIMAL(10,2) NOT NULL,
    discount_rate DECIMAL(5,2) NOT NULL DEFAULT 0,
    line_total    DECIMAL(10,2) NOT NULL
);
COMMENT ON TABLE  order_items            IS '注文明細。1注文に複数行';
COMMENT ON COLUMN order_items.unit_price IS '注文確定時の単価。product_variants.base_priceとは一致しない場合がある';

CREATE TABLE order_status_history (
    history_id  INTEGER PRIMARY KEY,
    order_id    INTEGER  NOT NULL REFERENCES orders(order_id),
    from_status SMALLINT,
    to_status   SMALLINT NOT NULL,
    changed_at  TIMESTAMP NOT NULL DEFAULT NOW(),
    changed_by  INTEGER,
    note        VARCHAR
);
COMMENT ON TABLE order_status_history IS '注文ステータスの変更履歴';

CREATE TABLE returns (
    return_id    INTEGER PRIMARY KEY,
    order_id     INTEGER      NOT NULL REFERENCES orders(order_id),
    reason_cd    VARCHAR(10)  NOT NULL,
    ret_status   SMALLINT     NOT NULL DEFAULT 1,
    refund_amt   DECIMAL(10,2),
    requested_at TIMESTAMP    NOT NULL DEFAULT NOW(),
    resolved_at  TIMESTAMP
);
COMMENT ON TABLE  returns           IS '返品・返金リクエスト';
COMMENT ON COLUMN returns.reason_cd IS '返品理由: DEF=defective, WI=wrong_item, NAD=not_as_described, COM=change_of_mind, DIT=damaged_in_transit';

CREATE TABLE return_items (
    return_id    INTEGER NOT NULL REFERENCES returns(return_id),
    item_id      INTEGER NOT NULL REFERENCES order_items(item_id),
    qty_returned INTEGER NOT NULL CHECK (qty_returned > 0),
    PRIMARY KEY (return_id, item_id)
);

CREATE TABLE order_events (
    event_id   BIGINT PRIMARY KEY,
    order_id   INTEGER      NOT NULL,
    event_type VARCHAR(30)  NOT NULL,
    payload    VARCHAR,
    created_at TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE order_events IS 'Webhookイベントログ。分析用途では使用非推奨（high cardinality）';

-- ============================================================
-- ドメイン4: 在庫（3テーブル）
-- ============================================================

CREATE TABLE warehouses (
    warehouse_id   INTEGER PRIMARY KEY,
    warehouse_name VARCHAR(100) NOT NULL,
    region_cd      VARCHAR(20)  NOT NULL,
    address        VARCHAR,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE warehouses IS '倉庫マスタ';

CREATE TABLE inventory (
    inventory_id  INTEGER PRIMARY KEY,
    variant_id    INTEGER  NOT NULL REFERENCES product_variants(variant_id),
    warehouse_id  INTEGER  NOT NULL REFERENCES warehouses(warehouse_id),
    qty_on_hand   INTEGER  NOT NULL DEFAULT 0,
    qty_reserved  INTEGER  NOT NULL DEFAULT 0,
    qty_available INTEGER  NOT NULL DEFAULT 0,
    snapshot_date DATE     NOT NULL DEFAULT CURRENT_DATE
);
COMMENT ON TABLE  inventory               IS '在庫スナップショット（日次）。最新は snapshot_date = CURRENT_DATE';
COMMENT ON COLUMN inventory.qty_available IS '引当後の実際の出荷可能数 = qty_on_hand - qty_reserved';

CREATE TABLE inventory_transactions (
    txn_id       INTEGER PRIMARY KEY,
    variant_id   INTEGER      NOT NULL REFERENCES product_variants(variant_id),
    warehouse_id INTEGER      NOT NULL REFERENCES warehouses(warehouse_id),
    txn_type     VARCHAR(20)  NOT NULL,
    qty_delta    INTEGER      NOT NULL,
    ref_order_id INTEGER,
    txn_at       TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE inventory_transactions IS '在庫変動トランザクション';

-- ============================================================
-- ドメイン5: 配送（3テーブル）
-- ============================================================

CREATE TABLE carriers (
    carrier_id   INTEGER PRIMARY KEY,
    carrier_name VARCHAR(50) NOT NULL,
    carrier_code VARCHAR(10) NOT NULL UNIQUE
);
COMMENT ON TABLE carriers IS '運送会社マスタ';

CREATE TABLE shipments (
    shipment_id        INTEGER PRIMARY KEY,
    order_id           INTEGER   NOT NULL REFERENCES orders(order_id),
    carrier_id         INTEGER   REFERENCES carriers(carrier_id),
    tracking_no        VARCHAR(50),
    shipped_at         TIMESTAMP,
    estimated_delivery DATE,
    delivered_at       TIMESTAMP,
    shp_status         SMALLINT  NOT NULL DEFAULT 1,
    dt                 VARCHAR(8) NOT NULL
);
COMMENT ON TABLE shipments IS '出荷情報。1注文に複数荷口が発生する場合あり';

CREATE TABLE delivery_failures (
    failure_id           INTEGER PRIMARY KEY,
    shipment_id          INTEGER NOT NULL REFERENCES shipments(shipment_id),
    failure_reason       VARCHAR(100),
    failed_at            TIMESTAMP NOT NULL DEFAULT NOW(),
    retry_scheduled_at   TIMESTAMP
);
COMMENT ON TABLE delivery_failures IS '配送失敗・再配送記録';

-- ============================================================
-- ドメイン6: マーケティング（3テーブル）
-- ============================================================

CREATE TABLE campaigns (
    campaign_id   INTEGER PRIMARY KEY,
    campaign_name VARCHAR(100) NOT NULL,
    campaign_type CHAR(1)      NOT NULL,
    starts_at     TIMESTAMP    NOT NULL,
    ends_at       TIMESTAMP    NOT NULL,
    budget_amt    DECIMAL(12,2),
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE coupons (
    coupon_id      INTEGER PRIMARY KEY,
    coupon_code    VARCHAR(30)  NOT NULL UNIQUE,
    campaign_id    INTEGER      REFERENCES campaigns(campaign_id),
    discount_type  SMALLINT     NOT NULL,
    discount_value DECIMAL(10,2) NOT NULL,
    min_order_amt  DECIMAL(10,2) DEFAULT 0,
    max_uses       INTEGER,
    used_count     INTEGER      NOT NULL DEFAULT 0,
    expires_at     TIMESTAMP,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE coupons IS 'クーポン定義';

CREATE TABLE coupon_usage (
    usage_id    INTEGER PRIMARY KEY,
    coupon_id   INTEGER   NOT NULL REFERENCES coupons(coupon_id),
    order_id    INTEGER   NOT NULL REFERENCES orders(order_id),
    customer_id INTEGER   NOT NULL REFERENCES customers(customer_id),
    used_at     TIMESTAMP NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE coupon_usage IS 'クーポン使用履歴';

-- ============================================================
-- 共通
-- ============================================================

CREATE TABLE staff (
    staff_id   INTEGER PRIMARY KEY,
    staff_name VARCHAR(100) NOT NULL,
    dept       VARCHAR(50),
    role_cd    SMALLINT     NOT NULL DEFAULT 1,
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE
);
COMMENT ON TABLE staff IS 'スタッフマスタ（顧客対応・在庫管理）';

CREATE TABLE reviews (
    review_id   INTEGER PRIMARY KEY,
    product_id  INTEGER  NOT NULL REFERENCES products(product_id),
    customer_id INTEGER  NOT NULL REFERENCES customers(customer_id),
    order_id    INTEGER  REFERENCES orders(order_id),
    rating      SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     VARCHAR,
    mod_status  SMALLINT NOT NULL DEFAULT 0,
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE  reviews            IS '商品レビュー（表示前にmod_statusで承認フロー）';
COMMENT ON COLUMN reviews.mod_status IS 'モデレーションステータス: 0=pending, 1=approved, 2=rejected';
"""

SEED_SQL = """
INSERT INTO carriers VALUES
(1,'ヤマト運輸','YAMATO'),(2,'佐川急便','SAGAWA'),
(3,'日本郵便','JP_POST'),(4,'Amazon Logistics','AMZ_LOG');

INSERT INTO warehouses VALUES
(1,'東京DC','JP-EAST','東京都江東区',true),
(2,'大阪DC','JP-WEST','大阪府摂津市',true),
(3,'仙台DC','JP-NORTH','宮城県仙台市',true),
(4,'海外倉庫','OVERSEAS','Singapore',true);

INSERT INTO categories VALUES
(1,'ファッション',NULL,1,true),(2,'家電',NULL,2,true),(3,'食品・飲料',NULL,3,true),
(4,'スポーツ',NULL,4,true),(5,'メンズ服',1,1,true),(6,'レディース服',1,2,true),
(7,'スマートフォン',2,1,true),(8,'PC・タブレット',2,2,true),(9,'飲料',3,1,true),
(10,'スナック',3,2,true),(11,'アウトドア',4,1,true),(12,'フィットネス',4,2,true);

INSERT INTO product_tags VALUES
(1,'new_arrival'),(2,'sale'),(3,'bestseller'),(4,'limited'),(5,'eco_friendly');

INSERT INTO products VALUES
(1,'SKU-001','プレミアムコットンTシャツ',5,1,'高品質オーガニックコットン',200,false,'2024-01-01'),
(2,'SKU-002','スリムフィットジーンズ',5,1,'ストレッチデニム素材',700,false,'2024-01-01'),
(3,'SKU-003','フローラルワンピース',6,1,'春夏シーズン向け',350,false,'2024-01-01'),
(4,'SKU-004','iPhone 15ケース',7,1,'ポリカーボネート製',50,false,'2024-01-01'),
(5,'SKU-005','ワイヤレスイヤホンProX',7,1,'ノイズキャンセリング対応',45,false,'2024-01-01'),
(6,'SKU-006','ゲーミングキーボードMX',8,1,'メカニカルスイッチ',1200,false,'2024-01-01'),
(7,'SKU-007','プレミアムコーヒー豆 250g',9,1,'エチオピア産シングルオリジン',280,false,'2024-01-01'),
(8,'SKU-008','プロテインバー 24本セット',10,1,'チョコレート味',1200,false,'2024-01-01'),
(9,'SKU-009','登山バックパック 45L',11,1,'防水素材・軽量設計',1500,false,'2024-01-01'),
(10,'SKU-010','ヨガマット 6mm',12,1,'滑り止め加工',900,false,'2024-01-01'),
(11,'SKU-011','旧型スマートウォッチ v1',7,2,'※後継機あり',45,false,'2022-01-01'),
(12,'SKU-012','デジタルギフトカード',7,1,'メール送付',0,true,'2024-01-01');

INSERT INTO product_variants VALUES
(1,1,'白/Sサイズ','BAR-001-WS',2980,NULL,800,50),
(2,1,'白/Mサイズ','BAR-001-WM',2980,NULL,800,80),
(3,1,'黒/Mサイズ','BAR-001-BM',2980,2480,800,30),
(4,2,'28インチ','BAR-002-28',7980,NULL,3200,25),
(5,2,'30インチ','BAR-002-30',7980,NULL,3200,20),
(6,3,'ブルー/Mサイズ','BAR-003-BM',4980,3980,1500,40),
(7,4,'クリア','BAR-004-CL',1980,NULL,400,200),
(8,5,'ブラック','BAR-005-BK',18800,14800,6000,60),
(9,6,'テンキーレス','BAR-006-TK',12800,NULL,4500,35),
(10,7,'ミディアム','BAR-007-MD',2200,NULL,600,150),
(11,8,'チョコ/24本','BAR-008-CH',3600,2900,900,80),
(12,9,'オリーブ','BAR-009-OL',24800,NULL,8000,15),
(13,10,'パープル','BAR-010-PU',3980,NULL,1200,60),
(14,12,'1000円分','BAR-012-1K',1000,NULL,1000,0),
(15,12,'3000円分','BAR-012-3K',3000,NULL,3000,0);

INSERT INTO product_tag_map VALUES
(1,3),(2,3),(3,1),(4,1),(5,1),(5,2),(7,4),(8,2),(9,3),(10,1),(11,2);

INSERT INTO customers VALUES
(1,'tanaka@example.com','太郎','田中',3,145800.00,true,'2023-01-15','2024-02-01'),
(2,'suzuki@example.com','花子','鈴木',2,38500.00,true,'2023-03-20','2024-01-15'),
(3,'yamamoto@example.com','一郎','山本',1,9800.00,true,'2023-11-01','2024-03-05'),
(4,'sato@example.com','美咲','佐藤',4,892000.00,true,'2022-06-10','2024-02-14'),
(5,'ito@example.com','健二','伊藤',2,52300.00,true,'2023-07-22','2024-03-20'),
(6,'watanabe@example.com','明子','渡辺',1,3200.00,true,'2024-01-05','2024-01-05'),
(7,'nakamura@example.com','隆','中村',3,198000.00,true,'2022-12-01','2024-05-10'),
(8,'kobayashi@example.com','純子','小林',1,0.00,false,'2023-05-15','2023-08-01'),
(9,'kato@example.com','誠','加藤',2,67400.00,true,'2023-09-10','2024-06-15'),
(10,'yoshida@example.com','裕子','吉田',1,12400.00,true,'2024-07-20','2024-12-10');

INSERT INTO customer_addresses VALUES
(1,1,3,'135-0016','東京都','江東区','東陽1-1-1',NULL,true,'2023-01-15'),
(2,2,1,'530-0001','大阪府','大阪市北区','梅田1-1',NULL,true,'2023-03-20'),
(3,3,3,'060-0001','北海道','札幌市中央区','北1西1',NULL,true,'2023-11-01'),
(4,4,3,'460-0001','愛知県','名古屋市中区','栄1-1',NULL,true,'2022-06-10'),
(5,5,1,'810-0001','福岡県','福岡市中央区','天神1-1',NULL,true,'2023-07-22'),
(6,1,2,'135-0016','東京都','江東区','東陽2-2-2',NULL,false,'2024-02-01');

INSERT INTO customer_segments VALUES
(1,'高頻度購買層','過去90日に3回以上購入','2024-01-01'),
(2,'休眠顧客','90〜180日間購入なし','2024-01-01'),
(3,'高LTV顧客','LTV 10万円以上','2024-01-01'),
(4,'新規顧客','登録30日以内','2024-01-01');

INSERT INTO segment_members VALUES
(1,1,'2024-11-01'),(1,4,'2024-11-01'),(1,7,'2024-11-01'),
(2,6,'2024-10-01'),(2,8,'2024-10-01'),
(3,4,'2024-01-01'),(3,7,'2024-01-01'),
(4,3,'2023-11-01');

INSERT INTO staff VALUES
(1,'山田 管理者','システム',99,true),(2,'加藤 CS担当','カスタマーCS',1,true),
(3,'鈴木 物流','物流',2,true),(4,'中村 マネ','物流',3,true);

INSERT INTO campaigns VALUES
(1,'2024夏セール','B','2024-07-01','2024-08-31',500000,false),
(2,'新規会員歓迎メール','E','2024-01-01','2024-12-31',100000,true),
(3,'SNS限定クーポン','S','2024-09-01','2024-09-30',200000,false),
(4,'プッシュ通知秋キャンペーン','P','2024-10-01','2024-10-31',150000,false),
(5,'年末セール2024','B','2024-12-01','2024-12-31',800000,false);

INSERT INTO coupons VALUES
(1,'SUMMER10',1,2,10.00,3000,5000,3821,'2024-08-31',false),
(2,'WELCOME500',2,1,500.00,2000,NULL,1205,'2024-12-31',true),
(3,'SNS300',3,1,300.00,1500,2000,1998,'2024-09-30',false),
(4,'FREESHIP',3,3,0.00,1000,3000,2456,'2024-09-30',false),
(5,'YEAR10',5,2,10.00,5000,10000,4102,'2024-12-31',false);

INSERT INTO orders VALUES
(1,1,5,'2024-01-15',21780,0,2178,0,23958,NULL,'20240115','WEB','2024-01-15','2024-01-15'),
(2,2,5,'2024-01-20',2980,0,298,500,3778,NULL,'20240120','IOS','2024-01-20','2024-01-20'),
(3,1,5,'2024-02-10',18800,4000,1480,0,16280,'SUMMER10','20240210','WEB','2024-02-10','2024-02-10'),
(4,4,5,'2024-02-14',24800,0,2480,0,27280,NULL,'20240214','WEB','2024-02-14','2024-02-14'),
(5,3,5,'2024-03-05',3600,0,360,500,4460,'WELCOME500','20240305','ANDROID','2024-03-05','2024-03-05'),
(6,5,5,'2024-03-20',7980,0,798,500,9278,NULL,'20240320','WEB','2024-03-20','2024-03-20'),
(7,4,5,'2024-04-01',12800,0,1280,0,14080,NULL,'20240401','WEB','2024-04-01','2024-04-01'),
(8,1,5,'2024-04-15',5960,0,596,500,7056,NULL,'20240415','WEB','2024-04-15','2024-04-15'),
(9,7,5,'2024-05-10',18800,2480,1632,0,17952,'SUMMER10','20240510','IOS','2024-05-10','2024-05-10'),
(10,2,5,'2024-05-20',3980,0,398,500,4878,NULL,'20240520','ANDROID','2024-05-20','2024-05-20'),
(11,4,6,'2024-06-01',2200,0,220,500,2920,NULL,'20240601','WEB','2024-06-01','2024-06-01'),
(12,9,5,'2024-06-15',22800,0,2280,0,25080,NULL,'20240615','WEB','2024-06-15','2024-06-15'),
(13,7,5,'2024-07-04',7960,796,717,0,7881,'SUMMER10','20240704','WEB','2024-07-04','2024-07-04'),
(14,1,5,'2024-07-20',3980,0,398,0,4378,NULL,'20240720','WEB','2024-07-20','2024-07-20'),
(15,10,5,'2024-08-01',2980,0,298,500,3778,'WELCOME500','20240801','IOS','2024-08-01','2024-08-01'),
(16,4,5,'2024-08-15',18800,0,1880,0,20680,NULL,'20240815','API','2024-08-15','2024-08-15'),
(17,5,5,'2024-09-01',3600,0,360,500,4460,NULL,'20240901','WEB','2024-09-01','2024-09-01'),
(18,7,5,'2024-09-20',24800,0,2480,0,27280,NULL,'20240920','WEB','2024-09-20','2024-09-20'),
(19,9,5,'2024-10-05',12800,0,1280,0,14080,NULL,'20241005','WEB','2024-10-05','2024-10-05'),
(20,1,4,'2024-10-20',18800,0,1880,0,20680,NULL,'20241020','WEB','2024-10-20','2024-10-20'),
(21,2,3,'2024-11-01',7980,0,798,500,9278,NULL,'20241101','WEB','2024-11-01','2024-11-01'),
(22,4,5,'2024-11-15',3980,0,398,0,4378,NULL,'20241115','WEB','2024-11-15','2024-11-15'),
(23,3,5,'2024-12-01',2200,0,220,500,2920,NULL,'20241201','WEB','2024-12-01','2024-12-01'),
(24,10,5,'2024-12-10',21780,2178,1960,0,21562,'YEAR10','20241210','WEB','2024-12-10','2024-12-10'),
(25,5,2,'2025-01-05',12800,0,1280,0,14080,NULL,'20250105','IOS','2025-01-05','2025-01-05'),
(26,7,5,'2025-01-15',3600,0,360,500,4460,NULL,'20250115','WEB','2025-01-15','2025-01-15'),
(27,9,5,'2025-01-25',7980,0,798,500,9278,NULL,'20250125','WEB','2025-01-25','2025-01-25'),
(28,1,5,'2025-02-01',18800,0,1880,0,20680,NULL,'20250201','WEB','2025-02-01','2025-02-01'),
(29,4,1,'2025-02-10',24800,0,2480,0,27280,NULL,'20250210','WEB','2025-02-10','2025-02-10'),
(30,2,5,'2025-02-20',3980,0,398,500,4878,NULL,'20250220','WEB','2025-02-20','2025-02-20');

INSERT INTO order_items VALUES
(1,1,8,1,18800,0,18800),(2,1,3,1,2980,0,2980),(3,2,1,1,2980,0,2980),
(4,3,8,1,18800,21.3,14800),(5,4,12,1,24800,0,24800),(6,5,11,2,1800,0,3600),
(7,6,4,2,3990,0,7980),(8,7,9,1,12800,0,12800),(9,8,3,1,2980,0,2980),
(10,8,7,1,1980,0,1980),(11,9,8,1,18800,13.2,16320),(12,10,6,1,3980,0,3980),
(13,12,8,1,18800,0,18800),(14,12,9,1,4000,0,4000),(15,13,2,1,2980,0,2980),
(16,13,6,1,4980,0,4980),(17,14,6,1,3980,0,3980),(18,15,1,1,2980,0,2980),
(19,16,8,1,18800,0,18800),(20,17,11,2,1800,0,3600),(21,18,12,1,24800,0,24800),
(22,19,9,1,12800,0,12800),(23,20,8,1,18800,0,18800),(24,21,4,2,3990,0,7980),
(25,22,6,1,3980,0,3980),(26,23,10,2,1100,0,2200),(27,24,1,2,2980,0,5960),
(28,24,7,1,1980,0,1980),(29,24,3,1,2980,0,2980),(30,25,9,1,12800,0,12800),
(31,26,11,2,1800,0,3600),(32,27,4,2,3990,0,7980),(33,28,8,1,18800,0,18800),
(34,29,12,1,24800,0,24800),(35,30,6,1,3980,0,3980);

INSERT INTO order_status_history VALUES
(1,1,NULL,1,'2024-01-15 10:00:00',NULL,NULL),
(2,1,1,2,'2024-01-15 10:05:00',NULL,NULL),
(3,1,2,3,'2024-01-15 10:10:00',3,NULL),
(4,1,3,4,'2024-01-16 09:00:00',3,NULL),
(5,1,4,5,'2024-01-18 14:00:00',NULL,NULL),
(6,11,NULL,1,'2024-06-01 12:00:00',NULL,NULL),
(7,11,1,6,'2024-06-02 09:00:00',2,'在庫切れのため');

INSERT INTO returns VALUES
(1,2,'DEF',4,3778.00,'2024-01-25','2024-01-28'),
(2,5,'NAD',4,4460.00,'2024-03-10','2024-03-13'),
(3,10,'COM',3,NULL,'2024-05-22','2024-05-23'),
(4,13,'WI',4,2980.00,'2024-07-06','2024-07-09');

INSERT INTO return_items VALUES
(1,3,1),(2,6,2),(4,15,1);

INSERT INTO shipments VALUES
(1,1,1,'YMT-001-2024','2024-01-16 09:00:00','2024-01-18','2024-01-18 14:00:00',3,'20240116'),
(2,2,2,'SGW-002-2024','2024-01-21 10:00:00','2024-01-23','2024-01-23 11:00:00',3,'20240121'),
(3,3,1,'YMT-003-2024','2024-02-11 09:00:00','2024-02-13','2024-02-13 15:00:00',3,'20240211'),
(4,4,3,'JP-004-2024','2024-02-15 10:00:00','2024-02-17','2024-02-17 12:00:00',3,'20240215'),
(5,5,1,'YMT-005-2024','2024-03-06 09:00:00','2024-03-08','2024-03-08 16:00:00',3,'20240306'),
(6,20,1,'YMT-020-2024','2024-10-21 09:00:00','2024-10-23',NULL,2,'20241021'),
(7,25,2,'SGW-025-2025','2025-01-07 10:00:00','2025-01-09',NULL,2,'20250107'),
(8,28,1,'YMT-028-2025','2025-02-02 09:00:00','2025-02-04','2025-02-04 14:00:00',3,'20250202');

INSERT INTO inventory VALUES
(1,1,1,30,5,25,CURRENT_DATE),(2,2,1,50,10,40,CURRENT_DATE),
(3,3,1,20,3,17,CURRENT_DATE),(4,4,1,15,2,13,CURRENT_DATE),
(5,5,1,15,2,13,CURRENT_DATE),(6,6,2,25,5,20,CURRENT_DATE),
(7,7,1,180,15,165,CURRENT_DATE),(8,8,1,40,8,32,CURRENT_DATE),
(9,8,2,20,3,17,CURRENT_DATE),(10,9,1,25,4,21,CURRENT_DATE),
(11,10,1,120,20,100,CURRENT_DATE),(12,11,3,80,5,75,CURRENT_DATE),
(13,12,2,10,1,9,CURRENT_DATE),(14,13,1,50,8,42,CURRENT_DATE);

INSERT INTO coupon_usage VALUES
(1,1,3,1,'2024-02-10'),(2,2,5,3,'2024-03-05'),
(3,1,9,7,'2024-05-10'),(4,1,13,7,'2024-07-04'),
(5,2,15,10,'2024-08-01'),(6,5,24,10,'2024-12-10');

INSERT INTO reviews VALUES
(1,5,1,1,5,'音質最高！ノイキャンも優秀です',1,'2024-01-20'),
(2,1,2,2,4,'素材が良くて着心地いいです',1,'2024-01-25'),
(3,9,4,4,5,'軽くて丈夫。登山で大活躍',1,'2024-02-20'),
(4,7,3,5,4,'コーヒーが本当においしい',1,'2024-03-10'),
(5,5,7,9,3,'値段の割には普通かな',1,'2024-05-15'),
(6,9,7,18,5,'2個目購入。やはりこれが一番',1,'2024-09-25'),
(7,1,2,30,4,'また購入しました',1,'2025-02-22'),
(8,5,9,12,1,'初期不良あり。交換してもらいました',0,'2024-06-20'),
(9,6,1,7,5,'タイピングが気持ちいい！',0,'2024-04-10');

INSERT INTO cust_master_old VALUES
('C0001','田中太郎','2020-01-01','Y'),
('C0002','鈴木花子','2020-02-01','Y'),
('C0003','山本一郎','2021-01-01','N');
"""


def setup():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed existing DB: {DB_PATH}")

    con = duckdb.connect(DB_PATH)
    print("Creating schema...")
    # スキーマはステートメントごとに分割して実行
    for stmt in SCHEMA_SQL.split(";"):
        stmt = stmt.strip()
        if stmt:
            con.execute(stmt)
    print("Inserting seed data...")
    # FK制約の依存関係順に、セミコロン区切りを1件ずつ実行
    # ただし categories は自己参照FKがあるため親→子の順に2段階で挿入する
    stmts = [s.strip() for s in SEED_SQL.split(";") if s.strip()]
    for stmt in stmts:
        if stmt.upper().startswith("INSERT INTO CATEGORIES"):
            # 親カテゴリ（parent_id IS NULL）を先に、子を後に
            con.execute("""
                INSERT INTO categories VALUES
                (1,'ファッション',NULL,1,true),(2,'家電',NULL,2,true),
                (3,'食品・飲料',NULL,3,true),(4,'スポーツ',NULL,4,true)
            """)
            con.execute("""
                INSERT INTO categories VALUES
                (5,'メンズ服',1,1,true),(6,'レディース服',1,2,true),
                (7,'スマートフォン',2,1,true),(8,'PC・タブレット',2,2,true),
                (9,'飲料',3,1,true),(10,'スナック',3,2,true),
                (11,'アウトドア',4,1,true),(12,'フィットネス',4,2,true)
            """)
        else:
            con.execute(stmt)
    con.close()

    # 確認
    con = duckdb.connect(DB_PATH, read_only=True)
    tables = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='main' ORDER BY 1"
    ).fetchall()
    print(f"\n✅ DB created: {DB_PATH}")
    print(f"   Tables: {len(tables)}")
    for t in tables:
        cnt = con.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
        print(f"   - {t[0]:35s} {cnt:5d} rows")
    con.close()


if __name__ == "__main__":
    setup()
