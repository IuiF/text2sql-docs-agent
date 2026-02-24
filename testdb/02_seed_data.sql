-- ============================================================
-- シードデータ（テスト用）
-- ============================================================

-- carriers
INSERT INTO carriers (carrier_name, carrier_code) VALUES
    ('ヤマト運輸',   'YAMATO'),
    ('佐川急便',     'SAGAWA'),
    ('日本郵便',     'JP_POST'),
    ('Amazon Logistics', 'AMZ_LOG');

-- warehouses
INSERT INTO warehouses (warehouse_name, region_cd, address) VALUES
    ('東京DC',   'JP-EAST',  '東京都江東区'),
    ('大阪DC',   'JP-WEST',  '大阪府摂津市'),
    ('仙台DC',   'JP-NORTH', '宮城県仙台市'),
    ('海外倉庫', 'OVERSEAS', 'Singapore');

-- categories（階層構造）
INSERT INTO categories (category_name, parent_id, display_order) VALUES
    ('ファッション',     NULL, 1),
    ('家電',             NULL, 2),
    ('食品・飲料',       NULL, 3),
    ('スポーツ',         NULL, 4),
    ('メンズ服',         1,    1),
    ('レディース服',     1,    2),
    ('スマートフォン',   2,    1),
    ('PC・タブレット',   2,    2),
    ('飲料',             3,    1),
    ('スナック',         3,    2),
    ('アウトドア',       4,    1),
    ('フィットネス',     4,    2);

-- product_tags
INSERT INTO product_tags (tag_name) VALUES
    ('new_arrival'), ('sale'), ('bestseller'), ('limited'), ('eco_friendly');

-- products（prd_status: 0=draft,1=active,2=discontinued,3=archived）
INSERT INTO products (sku, product_name, category_id, prd_status, description, weight_g, is_digital) VALUES
    ('SKU-001', 'プレミアムコットンTシャツ',  5, 1, '高品質オーガニックコットン', 200, FALSE),
    ('SKU-002', 'スリムフィットジーンズ',     5, 1, 'ストレッチデニム素材',       700, FALSE),
    ('SKU-003', 'フローラルワンピース',        6, 1, '春夏シーズン向け',           350, FALSE),
    ('SKU-004', 'iPhone 15ケース',             7, 1, 'ポリカーボネート製',         50,  FALSE),
    ('SKU-005', 'ワイヤレスイヤホンProX',      7, 1, 'ノイズキャンセリング対応',  45,  FALSE),
    ('SKU-006', 'ゲーミングキーボードMX',     8, 1, 'メカニカルスイッチ',         1200,FALSE),
    ('SKU-007', 'プレミアムコーヒー豆 250g', 9, 1, 'エチオピア産シングルオリジン', 280, FALSE),
    ('SKU-008', 'プロテインバー 24本セット',  10, 1, 'チョコレート味',             1200,FALSE),
    ('SKU-009', '登山バックパック 45L',        11, 1, '防水素材・軽量設計',        1500,FALSE),
    ('SKU-010', 'ヨガマット 6mm',              12, 1, '滑り止め加工',              900, FALSE),
    ('SKU-011', '旧型スマートウォッチ v1',    7, 2, '※後継機あり',              45,  FALSE),
    ('SKU-012', 'デジタルギフトカード',        7, 1, 'メール送付',                0,   TRUE);

-- product_variants
INSERT INTO product_variants (product_id, variant_name, barcode, base_price, sale_price, cost_price, stock_qty) VALUES
    (1, '白/Sサイズ',  'BAR-001-WS', 2980, NULL,   800,  50),
    (1, '白/Mサイズ',  'BAR-001-WM', 2980, NULL,   800,  80),
    (1, '黒/Mサイズ',  'BAR-001-BM', 2980, 2480,   800,  30),
    (2, '28インチ',    'BAR-002-28', 7980, NULL,   3200, 25),
    (2, '30インチ',    'BAR-002-30', 7980, NULL,   3200, 20),
    (3, 'ブルー/Mサイズ','BAR-003-BM',4980, 3980,  1500, 40),
    (4, 'クリア',      'BAR-004-CL', 1980, NULL,    400, 200),
    (5, 'ブラック',    'BAR-005-BK', 18800,14800,  6000, 60),
    (6, 'テンキーレス','BAR-006-TK', 12800, NULL,  4500, 35),
    (7, 'ミディアム',  'BAR-007-MD', 2200, NULL,    600, 150),
    (8, 'チョコ/24本', 'BAR-008-CH', 3600, 2900,   900, 80),
    (9, 'オリーブ',    'BAR-009-OL', 24800, NULL,  8000, 15),
    (10,'パープル',    'BAR-010-PU', 3980, NULL,   1200, 60),
    (12,'1000円分',    'BAR-012-1K', 1000, NULL,   1000,  0),
    (12,'3000円分',    'BAR-012-3K', 3000, NULL,   3000,  0);

-- product_tag_map
INSERT INTO product_tag_map (product_id, tag_id) VALUES
    (1,3),(2,3),(3,1),(4,1),(5,1),(5,2),(7,4),(8,2),(9,3),(10,1),(11,2);

-- customers（tier_cd: 1=basic,2=silver,3=gold,4=platinum）
INSERT INTO customers (email, first_name, last_name, tier_cd, ltv_amt, is_active) VALUES
    ('tanaka@example.com',    '太郎', '田中', 3, 145800.00, TRUE),
    ('suzuki@example.com',    '花子', '鈴木', 2, 38500.00,  TRUE),
    ('yamamoto@example.com',  '一郎', '山本', 1, 9800.00,   TRUE),
    ('sato@example.com',      '美咲', '佐藤', 4, 892000.00, TRUE),
    ('ito@example.com',       '健二', '伊藤', 2, 52300.00,  TRUE),
    ('watanabe@example.com',  '明子', '渡辺', 1, 3200.00,   TRUE),
    ('nakamura@example.com',  '隆',   '中村', 3, 198000.00, TRUE),
    ('kobayashi@example.com', '純子', '小林', 1, 0.00,      FALSE),
    ('kato@example.com',      '誠',   '加藤', 2, 67400.00,  TRUE),
    ('yoshida@example.com',   '裕子', '吉田', 1, 12400.00,  TRUE);

-- customer_addresses（addr_type: 1=shipping,2=billing,3=both）
INSERT INTO customer_addresses (customer_id, addr_type, postal_code, prefecture, city, address_line1, is_default) VALUES
    (1, 3, '135-0016', '東京都', '江東区', '東陽1-1-1',   TRUE),
    (2, 1, '530-0001', '大阪府', '大阪市北区', '梅田1-1', TRUE),
    (3, 3, '060-0001', '北海道', '札幌市中央区', '北1西1', TRUE),
    (4, 3, '460-0001', '愛知県', '名古屋市中区', '栄1-1', TRUE),
    (5, 1, '810-0001', '福岡県', '福岡市中央区', '天神1-1',TRUE),
    (1, 2, '135-0016', '東京都', '江東区', '東陽2-2-2',   FALSE);

-- customer_segments
INSERT INTO customer_segments (segment_name, description) VALUES
    ('高頻度購買層',   '過去90日に3回以上購入'),
    ('休眠顧客',       '90〜180日間購入なし'),
    ('高LTV顧客',      'LTV 10万円以上'),
    ('新規顧客',       '登録30日以内');

-- segment_members
INSERT INTO segment_members (segment_id, customer_id) VALUES
    (1,1),(1,4),(1,7),
    (2,6),(2,8),
    (3,4),(3,7),
    (4,3);

-- staff（role_cd: 1=cs,2=ops,3=manager,99=admin）
INSERT INTO staff (staff_name, dept, role_cd) VALUES
    ('山田 管理者', 'システム',     99),
    ('加藤 CS担当', 'カスタマーCS', 1),
    ('鈴木 物流',   '物流',         2),
    ('中村 マネ',   '物流',         3);

-- campaigns（type: B=banner,E=email,S=sns,P=push）
INSERT INTO campaigns (campaign_name, campaign_type, starts_at, ends_at, budget_amt, is_active) VALUES
    ('2024夏セール',           'B', '2024-07-01', '2024-08-31', 500000, FALSE),
    ('新規会員歓迎メール',     'E', '2024-01-01', '2024-12-31', 100000, TRUE),
    ('SNS限定クーポン',        'S', '2024-09-01', '2024-09-30', 200000, FALSE),
    ('プッシュ通知秋キャンペーン','P','2024-10-01','2024-10-31', 150000, FALSE),
    ('年末セール2024',         'B', '2024-12-01', '2024-12-31', 800000, FALSE);

-- coupons（discount_type: 1=fixed_amount,2=percentage,3=free_shipping）
INSERT INTO coupons (coupon_code, campaign_id, discount_type, discount_value, min_order_amt, max_uses, used_count, expires_at, is_active) VALUES
    ('SUMMER10',  1, 2, 10.00, 3000,  5000, 3821, '2024-08-31', FALSE),
    ('WELCOME500',2, 1, 500.00, 2000, NULL, 1205, '2024-12-31', TRUE),
    ('SNS300',    3, 1, 300.00, 1500, 2000, 1998, '2024-09-30', FALSE),
    ('FREESHIP',  3, 3, 0.00,  1000, 3000, 2456, '2024-09-30', FALSE),
    ('YEAR10',    5, 2, 10.00, 5000, 10000, 4102,'2024-12-31', FALSE);

-- orders（status: 1=pending,2=confirmed,3=processing,4=shipped,5=delivered,6=cancelled）
INSERT INTO orders (customer_id, status, order_date, subtotal_amt, discount_amt, tax_amt, shipping_amt, total_amt, coupon_code, dt, channel) VALUES
    (1, 5, '2024-01-15', 21780, 0,    2178, 0,    23958, NULL,       '20240115', 'WEB'),
    (2, 5, '2024-01-20', 2980,  0,    298,  500,  3778,  NULL,       '20240120', 'IOS'),
    (1, 5, '2024-02-10', 18800, 4000, 1480, 0,    16280, 'SUMMER10', '20240210', 'WEB'),
    (4, 5, '2024-02-14', 24800, 0,    2480, 0,    27280, NULL,       '20240214', 'WEB'),
    (3, 5, '2024-03-05', 3600,  0,    360,  500,  4460,  'WELCOME500','20240305','ANDROID'),
    (5, 5, '2024-03-20', 7980,  0,    798,  500,  9278,  NULL,       '20240320', 'WEB'),
    (4, 5, '2024-04-01', 12800, 0,    1280, 0,    14080, NULL,       '20240401', 'WEB'),
    (1, 5, '2024-04-15', 5960,  0,    596,  500,  7056,  NULL,       '20240415', 'WEB'),
    (7, 5, '2024-05-10', 18800, 2480, 1632, 0,    17952, 'SUMMER10', '20240510', 'IOS'),
    (2, 5, '2024-05-20', 3980,  0,    398,  500,  4878,  NULL,       '20240520', 'ANDROID'),
    (4, 6, '2024-06-01', 2200,  0,    220,  500,  2920,  NULL,       '20240601', 'WEB'),
    (9, 5, '2024-06-15', 22800, 0,    2280, 0,    25080, NULL,       '20240615', 'WEB'),
    (7, 5, '2024-07-04', 7960,  796,  717,  0,    7881,  'SUMMER10', '20240704', 'WEB'),
    (1, 5, '2024-07-20', 3980,  0,    398,  0,    4378,  NULL,       '20240720', 'WEB'),
    (10,5, '2024-08-01', 2980,  0,    298,  500,  3778,  'WELCOME500','20240801','IOS'),
    (4, 5, '2024-08-15', 18800, 0,    1880, 0,    20680, NULL,       '20240815', 'API'),
    (5, 5, '2024-09-01', 3600,  0,    360,  500,  4460,  NULL,       '20240901', 'WEB'),
    (7, 5, '2024-09-20', 24800, 0,    2480, 0,    27280, NULL,       '20240920', 'WEB'),
    (9, 5, '2024-10-05', 12800, 0,    1280, 0,    14080, NULL,       '20241005', 'WEB'),
    (1, 4, '2024-10-20', 18800, 0,    1880, 0,    20680, NULL,       '20241020', 'WEB'),
    (2, 3, '2024-11-01', 7980,  0,    798,  500,  9278,  NULL,       '20241101', 'WEB'),
    (4, 5, '2024-11-15', 3980,  0,    398,  0,    4378,  NULL,       '20241115', 'WEB'),
    (3, 5, '2024-12-01', 2200,  0,    220,  500,  2920,  NULL,       '20241201', 'WEB'),
    (10,5, '2024-12-10', 21780, 2178, 1960, 0,    21562, 'YEAR10',   '20241210', 'WEB'),
    (5, 2, '2025-01-05', 12800, 0,    1280, 0,    14080, NULL,       '20250105', 'IOS'),
    (7, 5, '2025-01-15', 3600,  0,    360,  500,  4460,  NULL,       '20250115', 'WEB'),
    (9, 5, '2025-01-25', 7980,  0,    798,  500,  9278,  NULL,       '20250125', 'WEB'),
    (1, 5, '2025-02-01', 18800, 0,    1880, 0,    20680, NULL,       '20250201', 'WEB'),
    (4, 1, '2025-02-10', 24800, 0,    2480, 0,    27280, NULL,       '20250210', 'WEB'),
    (2, 5, '2025-02-20', 3980,  0,    398,  500,  4878,  NULL,       '20250220', 'WEB');

-- order_items（代表的な注文のみ）
INSERT INTO order_items (order_id, variant_id, qty, unit_price, discount_rate, line_total) VALUES
    (1, 8,  1, 18800, 0,    18800),
    (1, 3,  1, 2980,  0,    2980),
    (2, 1,  1, 2980,  0,    2980),
    (3, 8,  1, 18800, 21.3, 14800),
    (4, 12, 1, 24800, 0,    24800),
    (5, 11, 2, 1800,  0,    3600),
    (6, 4,  2, 3990,  0,    7980),
    (7, 9,  1, 12800, 0,    12800),
    (8, 3,  1, 2980,  0,    2980),
    (8, 7,  1, 1980,  0,    1980),
    (9, 8,  1, 18800, 13.2, 16320),
    (10,6,  1, 3980,  0,    3980),
    (12,8,  1, 18800, 0,    18800),
    (12,9,  1, 4000,  0,    4000),
    (13,2,  1, 2980,  0,    2980),
    (13,6,  1, 4980,  0,    4980),
    (14,6,  1, 3980,  0,    3980),
    (15,1,  1, 2980,  0,    2980),
    (16,8,  1, 18800, 0,    18800),
    (17,11, 2, 1800,  0,    3600),
    (18,12, 1, 24800, 0,    24800),
    (19,9,  1, 12800, 0,    12800),
    (20,8,  1, 18800, 0,    18800),
    (21,4,  2, 3990,  0,    7980),
    (22,6,  1, 3980,  0,    3980),
    (23,10, 2, 1100,  0,    2200),
    (24,1,  2, 2980,  0,    5960),
    (24,7,  1, 1980,  0,    1980),
    (24,3,  1, 2980,  0,    2980),
    (25,9,  1, 12800, 0,    12800),
    (26,11, 2, 1800,  0,    3600),
    (27,4,  2, 3990,  0,    7980),
    (28,8,  1, 18800, 0,    18800),
    (29,12, 1, 24800, 0,    24800),
    (30,6,  1, 3980,  0,    3980);

-- order_status_history（一部のみ）
INSERT INTO order_status_history (order_id, from_status, to_status, changed_at, changed_by) VALUES
    (1, NULL, 1, '2024-01-15 10:00:00', NULL),
    (1, 1, 2,    '2024-01-15 10:05:00', NULL),
    (1, 2, 3,    '2024-01-15 10:10:00', 3),
    (1, 3, 4,    '2024-01-16 09:00:00', 3),
    (1, 4, 5,    '2024-01-18 14:00:00', NULL),
    (11,NULL,1, '2024-06-01 12:00:00', NULL),
    (11,1,6,    '2024-06-02 09:00:00', 2);

-- returns（reason_cd: DEF=defective,WI=wrong_item,NAD=not_as_described,COM=change_of_mind,DIT=damaged_in_transit）
-- ret_status: 1=requested,2=approved,3=rejected,4=completed
INSERT INTO returns (order_id, reason_cd, ret_status, refund_amt, requested_at, resolved_at) VALUES
    (2,  'DEF', 4, 3778.00, '2024-01-25', '2024-01-28'),
    (5,  'NAD', 4, 4460.00, '2024-03-10', '2024-03-13'),
    (10, 'COM', 3, NULL,    '2024-05-22', '2024-05-23'),
    (13, 'WI',  4, 2980.00, '2024-07-06', '2024-07-09');

-- return_items
INSERT INTO return_items (return_id, item_id, qty_returned) VALUES
    (1, 3, 1),
    (2, 7, 2),
    (4, 13,1);

-- shipments（shp_status: 1=preparing,2=shipped,3=delivered,4=failed）
INSERT INTO shipments (order_id, carrier_id, tracking_no, shipped_at, estimated_delivery, delivered_at, shp_status, dt) VALUES
    (1, 1, 'YMT-001-2024', '2024-01-16 09:00:00', '2024-01-18', '2024-01-18 14:00:00', 3, '20240116'),
    (2, 2, 'SGW-002-2024', '2024-01-21 10:00:00', '2024-01-23', '2024-01-23 11:00:00', 3, '20240121'),
    (3, 1, 'YMT-003-2024', '2024-02-11 09:00:00', '2024-02-13', '2024-02-13 15:00:00', 3, '20240211'),
    (4, 3, 'JP-004-2024',  '2024-02-15 10:00:00', '2024-02-17', '2024-02-17 12:00:00', 3, '20240215'),
    (5, 1, 'YMT-005-2024', '2024-03-06 09:00:00', '2024-03-08', '2024-03-08 16:00:00', 3, '20240306'),
    (20,1, 'YMT-020-2024', '2024-10-21 09:00:00', '2024-10-23', NULL,                  2, '20241021'),
    (25,2, 'SGW-025-2025', '2025-01-07 10:00:00', '2025-01-09', NULL,                  2, '20250107'),
    (28,1, 'YMT-028-2025', '2025-02-02 09:00:00', '2025-02-04', '2025-02-04 14:00:00', 3, '20250202');

-- inventory（snapshot_date = 最新）
INSERT INTO inventory (variant_id, warehouse_id, qty_on_hand, qty_reserved, snapshot_date) VALUES
    (1,  1, 30, 5,  CURRENT_DATE),
    (2,  1, 50, 10, CURRENT_DATE),
    (3,  1, 20, 3,  CURRENT_DATE),
    (4,  1, 15, 2,  CURRENT_DATE),
    (5,  1, 15, 2,  CURRENT_DATE),
    (6,  2, 25, 5,  CURRENT_DATE),
    (7,  1, 180,15, CURRENT_DATE),
    (8,  1, 40, 8,  CURRENT_DATE),
    (8,  2, 20, 3,  CURRENT_DATE),
    (9,  1, 25, 4,  CURRENT_DATE),
    (10, 1, 120,20, CURRENT_DATE),
    (11, 3, 80, 5,  CURRENT_DATE),
    (12, 2, 10, 1,  CURRENT_DATE),
    (13, 1, 50, 8,  CURRENT_DATE);

-- coupon_usage
INSERT INTO coupon_usage (coupon_id, order_id, customer_id, used_at) VALUES
    (1, 3,  1, '2024-02-10'),
    (2, 5,  3, '2024-03-05'),
    (1, 9,  7, '2024-05-10'),
    (1, 13, 7, '2024-07-04'),
    (2, 15,10, '2024-08-01'),
    (5, 24,10, '2024-12-10');

-- reviews（mod_status: 0=pending,1=approved,2=rejected）
INSERT INTO reviews (product_id, customer_id, order_id, rating, comment, mod_status) VALUES
    (5, 1, 1,  5, '音質最高！ノイキャンも優秀です',    1),
    (1, 2, 2,  4, '素材が良くて着心地いいです',        1),
    (9, 4, 4,  5, '軽くて丈夫。登山で大活躍',         1),
    (7, 3, 5,  4, 'コーヒーが本当においしい',          1),
    (5, 7, 9,  3, '値段の割には普通かな',              1),
    (9, 7, 18, 5, '2個目購入。やはりこれが一番',       1),
    (1, 2, 30, 4, 'また購入しました',                  1),
    (5, 9, 12, 1, '初期不良あり。交換してもらいました', 0),
    (6, 1, 7,  5, 'タイピングが気持ちいい！',           0);

-- cust_master_old（廃止テーブルのダミーデータ）
INSERT INTO cust_master_old VALUES
    ('C0001', '田中太郎', '2020-01-01', 'Y'),
    ('C0002', '鈴木花子', '2020-02-01', 'Y'),
    ('C0003', '山本一郎', '2021-01-01', 'N');
