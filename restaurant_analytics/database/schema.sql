-- V1 schema for Multi-Store Restaurant Business Analytics
-- Store identity = brand + store name (do not merge same place-name across brands)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stores (
    store_id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_code TEXT NOT NULL UNIQUE,
    brand_name TEXT NOT NULL,
    store_name TEXT NOT NULL,
    business_type TEXT, -- 米线 / 果切 / ...
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS import_batches (
    batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_filename TEXT NOT NULL,
    file_sha256 TEXT NOT NULL,
    stored_path TEXT,
    sheet_names TEXT, -- JSON list
    data_type TEXT NOT NULL DEFAULT 'monthly_ledger',
    store_id INTEGER,
    period_label TEXT, -- e.g. 2026-11
    coverage_start TEXT,
    coverage_end TEXT,
    row_count INTEGER DEFAULT 0,
    issue_count INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'preview', -- preview|imported|replaced|revoked
    notes TEXT,
    imported_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

CREATE TABLE IF NOT EXISTS expense_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL,
    biz_date TEXT, -- YYYY-MM-DD
    date_filled INTEGER NOT NULL DEFAULT 0, -- 1 if forward-filled
    category_l1 TEXT,
    category_l2 TEXT,
    amount REAL,
    remark TEXT,
    source_row INTEGER,
    FOREIGN KEY (batch_id) REFERENCES import_batches(batch_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

CREATE TABLE IF NOT EXISTS income_daily (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL,
    biz_date TEXT,
    weekday TEXT,
    template_type TEXT NOT NULL, -- fruit_channels|simple_total|total_plus_sqb
    amount_main REAL, -- 金额 or channel-sum components handled in channels
    amount_sqb REAL, -- 收钱吧
    channel_meituan REAL,
    channel_taobao REAL,
    channel_jd REAL,
    channel_other REAL,
    amount_registered REAL, -- working definition for dashboard
    remark TEXT,
    source_row INTEGER,
    FOREIGN KEY (batch_id) REFERENCES import_batches(batch_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

CREATE TABLE IF NOT EXISTS income_remittance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL,
    biz_date TEXT,
    remittance_type TEXT, -- 类型 / 公司回款
    amount REAL,
    remark TEXT,
    source_row INTEGER,
    FOREIGN KEY (batch_id) REFERENCES import_batches(batch_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

CREATE TABLE IF NOT EXISTS quality_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    sheet_name TEXT,
    source_row INTEGER,
    field_name TEXT,
    severity TEXT NOT NULL, -- info|warning|error
    issue_code TEXT NOT NULL,
    message TEXT NOT NULL,
    raw_value TEXT,
    FOREIGN KEY (batch_id) REFERENCES import_batches(batch_id)
);

CREATE TABLE IF NOT EXISTS operation_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL, -- revoke_batch|backup|restore|import
    batch_id INTEGER,
    detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- V1.3: source file registry (L0)
CREATE TABLE IF NOT EXISTS source_files (
    source_file_id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_sha256 TEXT NOT NULL UNIQUE,
    original_filename TEXT NOT NULL,
    stored_path TEXT,
    size_bytes INTEGER,
    first_seen_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    last_seen_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- V1.3: mapping templates confirmed by user
CREATE TABLE IF NOT EXISTS mapping_templates (
    template_id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name TEXT NOT NULL,
    store_code TEXT,
    data_type TEXT NOT NULL DEFAULT 'monthly_ledger',
    header_signature TEXT NOT NULL,
    sheet_hints TEXT,
    confirmed INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS mapping_template_fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    source_sheet TEXT,
    original_column_name TEXT NOT NULL,
    column_index INTEGER,
    sample_values TEXT,
    standard_field TEXT,
    mapping_status TEXT NOT NULL DEFAULT 'pending', -- recommended|confirmed|pending|ignored
    confidence TEXT, -- high|medium|low
    notes TEXT,
    FOREIGN KEY (template_id) REFERENCES mapping_templates(template_id)
);

-- V1.3: data source catalog (product registry, not fake APIs)
CREATE TABLE IF NOT EXISTS data_source_catalog (
    source_key TEXT PRIMARY KEY,
    source_name TEXT NOT NULL,
    category TEXT,
    status TEXT NOT NULL, -- connected|pending_export|not_connected
    import_method TEXT,
    notes TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_expense_store_date ON expense_lines(store_id, biz_date);
CREATE INDEX IF NOT EXISTS idx_income_store_date ON income_daily(store_id, biz_date);
CREATE INDEX IF NOT EXISTS idx_batches_hash ON import_batches(file_sha256);
CREATE INDEX IF NOT EXISTS idx_batches_status ON import_batches(status);
CREATE INDEX IF NOT EXISTS idx_mapping_sig ON mapping_templates(header_signature);
