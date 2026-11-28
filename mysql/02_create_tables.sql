-- =============================================================
-- MSME CreditLens — 02 Create Tables
-- Strategy: separate fact tables per source grain. We never
--           mix cumulative with periodic in the same fact.
-- =============================================================
USE msme_creditlens;

-- -------- Dimensions --------
CREATE TABLE IF NOT EXISTS dim_state (
    state_code       VARCHAR(8)   NOT NULL,       -- ISO 3166-2:IN where possible
    state_name       VARCHAR(100) NOT NULL,       -- canonical uppercase
    state_type       VARCHAR(10)  NOT NULL,       -- 'STATE' | 'UT'
    region           VARCHAR(20),                 -- 'NORTH','SOUTH','EAST','WEST','NE','CENTRAL'
    PRIMARY KEY (state_code),
    UNIQUE KEY uq_state_name (state_name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_financial_year (
    fy_code          VARCHAR(10)  NOT NULL,       -- 'FY2023-24'
    fy_start_date    DATE         NOT NULL,       -- 2023-04-01
    fy_end_date      DATE         NOT NULL,       -- 2024-03-31
    PRIMARY KEY (fy_code)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_scheme (
    scheme_id        INT          NOT NULL AUTO_INCREMENT,
    scheme_code      VARCHAR(30)  NOT NULL,       -- 'CGTMSE', 'ECLGS_1_0', ...
    scheme_name      VARCHAR(120) NOT NULL,
    operator         VARCHAR(120) NOT NULL,       -- 'CGTMSE Trust / SIDBI' | 'NCGTC'
    launched_on      DATE,
    closed_on        DATE,                        -- NULL if active
    PRIMARY KEY (scheme_id),
    UNIQUE KEY uq_scheme_code (scheme_code)
) ENGINE=InnoDB;

-- -------- Source metadata (one row per CSV we ingest) --------
CREATE TABLE IF NOT EXISTS source_metadata (
    source_id        INT          NOT NULL AUTO_INCREMENT,
    source_file      VARCHAR(255) NOT NULL,
    source_url       VARCHAR(500) NOT NULL,
    retrieved_on     DATE         NOT NULL,
    data_as_of       DATE,
    reporting_basis  VARCHAR(40)  NOT NULL,       -- 'CUMULATIVE' | 'ANNUAL' | 'SNAPSHOT'
    notes            TEXT,
    PRIMARY KEY (source_id)
) ENGINE=InnoDB;

-- -------- Facts --------

-- CGTMSE state-wise CUMULATIVE snapshot (one snapshot date).
-- Grain: (state, data_as_of)
CREATE TABLE IF NOT EXISTS fact_cgtmse_state_cumulative (
    state_code        VARCHAR(8)  NOT NULL,
    data_as_of        DATE        NOT NULL,
    guarantees_count  BIGINT,
    amount_approved_cr DECIMAL(18,2),            -- INR crore
    source_id         INT         NOT NULL,
    PRIMARY KEY (state_code, data_as_of),
    CONSTRAINT fk_cgtmse_state_state  FOREIGN KEY (state_code)  REFERENCES dim_state(state_code),
    CONSTRAINT fk_cgtmse_state_src    FOREIGN KEY (source_id)   REFERENCES source_metadata(source_id),
    CONSTRAINT chk_cgtmse_state_amt   CHECK (amount_approved_cr IS NULL OR amount_approved_cr >= 0),
    CONSTRAINT chk_cgtmse_state_cnt   CHECK (guarantees_count   IS NULL OR guarantees_count   >= 0)
) ENGINE=InnoDB;

-- CGTMSE India-level annual / cumulative milestones.
-- Grain: (as_of_date)
CREATE TABLE IF NOT EXISTS fact_cgtmse_india_timeline (
    data_as_of          DATE          NOT NULL,
    fy_code             VARCHAR(10),
    cumulative_guarantees BIGINT,
    cumulative_amount_cr  DECIMAL(18,2),
    period_amount_cr      DECIMAL(18,2),         -- amount in the FY/period (where source gives it)
    source_id           INT           NOT NULL,
    notes               VARCHAR(255),
    PRIMARY KEY (data_as_of),
    CONSTRAINT fk_cgtmse_tl_fy   FOREIGN KEY (fy_code)   REFERENCES dim_financial_year(fy_code),
    CONSTRAINT fk_cgtmse_tl_src  FOREIGN KEY (source_id) REFERENCES source_metadata(source_id)
) ENGINE=InnoDB;

-- ECLGS scheme-version snapshots.
-- Grain: (scheme_id, as_of_date)
CREATE TABLE IF NOT EXISTS fact_eclgs_scheme_snapshot (
    scheme_id              INT          NOT NULL,
    data_as_of             DATE         NOT NULL,
    total_guarantees_issued BIGINT,
    total_amount_cr        DECIMAL(18,2),
    msme_guarantees_issued  BIGINT,
    msme_amount_cr         DECIMAL(18,2),
    source_id              INT          NOT NULL,
    notes                  VARCHAR(255),
    PRIMARY KEY (scheme_id, data_as_of),
    CONSTRAINT fk_eclgs_scheme  FOREIGN KEY (scheme_id) REFERENCES dim_scheme(scheme_id),
    CONSTRAINT fk_eclgs_src     FOREIGN KEY (source_id) REFERENCES source_metadata(source_id)
) ENGINE=InnoDB;

SELECT 'Tables created' AS status;
