-- =====================================================================
-- 01_schema.sql
-- 基于 AIS 数据的船舶轨迹动态监管与港口查询系统 —— 数据库结构
-- DBMS: MySQL 8.0 (InnoDB, utf8mb4)
-- 说明:
--   1) 本脚本可重复执行：按外键依赖逆序删除表后重建，不删除数据库本身。
--   2) 整库删除见 00_drop_database.sql（与正常初始化分离）。
--   3) 完整性约束：主键 / 外键 / 非空 / 唯一 / CHECK 取值范围 /
--      触发器（泊位时段冲突、泊位状态同步）。
-- =====================================================================

CREATE DATABASE IF NOT EXISTS ais_monitor
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE ais_monitor;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS data_quality_issue;
DROP TABLE IF EXISTS rejected_row;
DROP TABLE IF EXISTS track_point;
DROP TABLE IF EXISTS vessel_dock;
DROP TABLE IF EXISTS berth;
DROP TABLE IF EXISTS port;
DROP TABLE IF EXISTS vessel;
DROP TABLE IF EXISTS ais_raw;
DROP TABLE IF EXISTS import_batch;

SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 导入批次：用于幂等导入、数据溯源与重复批次识别
-- ---------------------------------------------------------------------
CREATE TABLE import_batch (
    BatchID      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '批次主键',
    BatchName    VARCHAR(64)     NOT NULL                COMMENT '批次名称，如 NOAA_TRACK_LA_20230601',
    SourceFile   VARCHAR(255)    NOT NULL                COMMENT '来源文件（相对路径）',
    FileSha256   CHAR(64)        NOT NULL                COMMENT '源文件 SHA-256，用于识别重复批次',
    TotalRows    INT UNSIGNED    NOT NULL DEFAULT 0      COMMENT '输入行数',
    SuccessRows  INT UNSIGNED    NOT NULL DEFAULT 0      COMMENT '成功入库行数',
    RejectedRows INT UNSIGNED    NOT NULL DEFAULT 0      COMMENT '拒绝/隔离行数',
    Status       VARCHAR(16)     NOT NULL DEFAULT 'RUNNING' COMMENT 'RUNNING/SUCCESS/FAILED/DUPLICATE',
    Note         VARCHAR(500)    NULL                    COMMENT '备注：字段映射、时区、口径等',
    ImportedAt   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '导入时间(UTC)',
    PRIMARY KEY (BatchID),
    UNIQUE KEY uk_batch_source_hash (SourceFile, FileSha256),
    CONSTRAINT chk_batch_status CHECK (Status IN ('RUNNING','SUCCESS','FAILED','DUPLICATE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据导入批次登记表';

-- ---------------------------------------------------------------------
-- 船舶静态档案
-- ---------------------------------------------------------------------
CREATE TABLE vessel (
    MMSI       CHAR(9)       NOT NULL                COMMENT '海上移动通信业务标识（9位数字）',
    ShipName   VARCHAR(64)   NULL                    COMMENT '船名，无来源时允许为空',
    IMO        CHAR(10)      NULL                    COMMENT 'IMO 编号，无来源时允许为空',
    CallSign   VARCHAR(16)   NULL                    COMMENT '呼号，无来源时允许为空',
    ShipType   VARCHAR(32)   NULL                    COMMENT '船型（归一化名称，如 Cargo/Tanker/Tug）',
    Length     DECIMAL(7,2)  NULL                    COMMENT '船长(米)',
    Width      DECIMAL(6,2)  NULL                    COMMENT '船宽(米)',
    Draft      DECIMAL(5,2)  NULL                    COMMENT '吃水(米)，随装载变化，不作为静态冲突项',
    DataSource VARCHAR(32)   NOT NULL                COMMENT '档案来源: KAGGLE_AIS_CSV / NOAA_AIS / MANUAL',
    Quality    VARCHAR(16)   NOT NULL DEFAULT 'PROVISIONAL' COMMENT 'CONFIRMED / PROVISIONAL / CONFLICT',
    Remark     VARCHAR(255)  NULL                    COMMENT '数据质量备注',
    CreatedAt  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    UpdatedAt  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (MMSI),
    KEY idx_vessel_name (ShipName),
    KEY idx_vessel_type (ShipType),
    KEY idx_vessel_source (DataSource),
    CONSTRAINT chk_vessel_mmsi  CHECK (MMSI REGEXP '^[0-9]{9}$'),
    CONSTRAINT chk_vessel_len   CHECK (Length IS NULL OR (Length > 0 AND Length <= 500)),
    CONSTRAINT chk_vessel_width CHECK (Width  IS NULL OR (Width  > 0 AND Width  <= 100)),
    CONSTRAINT chk_vessel_draft CHECK (Draft  IS NULL OR (Draft  >= 0 AND Draft  <= 40)),
    CONSTRAINT chk_vessel_quality CHECK (Quality IN ('CONFIRMED','PROVISIONAL','CONFLICT'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='船舶静态档案表';

-- ---------------------------------------------------------------------
-- 轨迹点（事实表）
-- 联合唯一键 (MMSI, Ts) 既保证同船同一时刻只有一条位置报告，
-- 又充当轨迹查询的核心复合索引（最左前缀 MMSI + 时间范围）。
-- ---------------------------------------------------------------------
CREATE TABLE track_point (
    TrackID     BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '轨迹点主键',
    MMSI        CHAR(9)         NOT NULL                COMMENT '船舶标识（外键）',
    Ts          DATETIME        NOT NULL                COMMENT '观测时间(UTC)',
    Latitude    DECIMAL(9,6)    NOT NULL                COMMENT '纬度',
    Longitude   DECIMAL(9,6)    NOT NULL                COMMENT '经度',
    SOG         DECIMAL(5,2)    NULL                    COMMENT '对地航速(节)',
    COG         DECIMAL(5,2)    NULL                    COMMENT '对地航向(度)',
    Heading     SMALLINT        NULL                    COMMENT '船首向(度)',
    NavStatus   VARCHAR(48)     NULL                    COMMENT '航行状态',
    SourceBatch BIGINT UNSIGNED NULL                    COMMENT '导入批次（外键）',
    SourceRow   INT UNSIGNED    NULL                    COMMENT '来源文件行号，用于逐点溯源',
    PRIMARY KEY (TrackID),
    UNIQUE KEY idx_track_mmsi_ts (MMSI, Ts),
    KEY idx_track_ts (Ts),
    KEY idx_track_batch (SourceBatch),
    CONSTRAINT fk_track_vessel FOREIGN KEY (MMSI) REFERENCES vessel (MMSI)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_track_batch FOREIGN KEY (SourceBatch) REFERENCES import_batch (BatchID)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_track_lat CHECK (Latitude  BETWEEN -90  AND 90),
    CONSTRAINT chk_track_lon CHECK (Longitude BETWEEN -180 AND 180),
    CONSTRAINT chk_track_sog CHECK (SOG IS NULL OR (SOG >= 0 AND SOG <= 102.2)),
    CONSTRAINT chk_track_cog CHECK (COG IS NULL OR (COG >= 0 AND COG < 360)),
    CONSTRAINT chk_track_hdg CHECK (Heading IS NULL OR (Heading >= 0 AND Heading < 360))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='船舶轨迹点表';

-- ---------------------------------------------------------------------
-- 港口
-- ---------------------------------------------------------------------
CREATE TABLE port (
    PortID     INT UNSIGNED  NOT NULL AUTO_INCREMENT COMMENT '港口主键',
    PortCode   VARCHAR(8)    NOT NULL                COMMENT 'UN/LOCODE，如 USLAX',
    PortName   VARCHAR(64)   NOT NULL                COMMENT '港口名称',
    Country    VARCHAR(64)   NOT NULL                COMMENT '所属国家/地区',
    Latitude   DECIMAL(9,6)  NULL                    COMMENT '港口参考纬度',
    Longitude  DECIMAL(9,6)  NULL                    COMMENT '港口参考经度',
    DataSource VARCHAR(32)   NOT NULL DEFAULT 'DEMO_SEED' COMMENT '数据来源',
    PRIMARY KEY (PortID),
    UNIQUE KEY uk_port_code (PortCode),
    UNIQUE KEY uk_port_name_country (PortName, Country),
    CONSTRAINT chk_port_lat CHECK (Latitude  BETWEEN -90  AND 90),
    CONSTRAINT chk_port_lon CHECK (Longitude BETWEEN -180 AND 180)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='港口基础信息表';

-- ---------------------------------------------------------------------
-- 泊位
-- Status 为冗余状态列，由 vessel_dock 上的触发器在同一事务内同步，
-- 查询界面同时用“未结束停靠记录”做校验，二者应始终一致。
-- ---------------------------------------------------------------------
CREATE TABLE berth (
    BerthID    INT UNSIGNED  NOT NULL AUTO_INCREMENT COMMENT '泊位主键',
    PortID     INT UNSIGNED  NOT NULL                COMMENT '所属港口（外键）',
    BerthName  VARCHAR(64)   NOT NULL                COMMENT '泊位名称',
    MaxLength  DECIMAL(7,2)  NOT NULL                COMMENT '最大靠泊船长(米)',
    MaxWidth   DECIMAL(6,2)  NULL                    COMMENT '最大靠泊船宽(米)',
    Status     VARCHAR(16)   NOT NULL DEFAULT 'FREE' COMMENT 'FREE / OCCUPIED（触发器同步）',
    DataSource VARCHAR(32)   NOT NULL DEFAULT 'DEMO_SEED' COMMENT '数据来源',
    PRIMARY KEY (BerthID),
    UNIQUE KEY uk_berth_name (PortID, BerthName),
    CONSTRAINT fk_berth_port FOREIGN KEY (PortID) REFERENCES port (PortID)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_berth_len CHECK (MaxLength > 0 AND MaxLength <= 500),
    CONSTRAINT chk_berth_width CHECK (MaxWidth IS NULL OR (MaxWidth > 0 AND MaxWidth <= 100)),
    CONSTRAINT chk_berth_status CHECK (Status IN ('FREE','OCCUPIED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='泊位配置表';

-- ---------------------------------------------------------------------
-- 停靠事件（船舶 × 泊位 的多对多联系表）
-- ---------------------------------------------------------------------
CREATE TABLE vessel_dock (
    DockID        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '停靠事件主键',
    MMSI          CHAR(9)         NOT NULL                COMMENT '船舶（外键）',
    BerthID       INT UNSIGNED    NOT NULL                COMMENT '泊位（外键）',
    ArrivalTime   DATETIME        NOT NULL                COMMENT '进港时间',
    DepartureTime DATETIME        NULL                    COMMENT '出港时间，进行中为 NULL',
    DataSource    VARCHAR(32)     NOT NULL DEFAULT 'DEMO' COMMENT 'DEMO / MANUAL / AIS_INFERRED',
    Note          VARCHAR(255)    NULL                    COMMENT '备注',
    CreatedAt     DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '登记时间',
    PRIMARY KEY (DockID),
    KEY idx_dock_berth_arrival (BerthID, ArrivalTime),
    KEY idx_dock_mmsi_arrival (MMSI, ArrivalTime),
    CONSTRAINT fk_dock_vessel FOREIGN KEY (MMSI) REFERENCES vessel (MMSI)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_dock_berth FOREIGN KEY (BerthID) REFERENCES berth (BerthID)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_dock_time CHECK (DepartureTime IS NULL OR DepartureTime >= ArrivalTime)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='船舶停靠事件表';

-- ---------------------------------------------------------------------
-- 原始 AIS 暂存表：保留 CSV 原始字段与逐行定位信息
-- ---------------------------------------------------------------------
CREATE TABLE ais_raw (
    RawID      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '暂存行主键',
    MMSI       VARCHAR(16)     NOT NULL                COMMENT '原始 MMSI 字符串（保留原值，不做补零）',
    NavStatus  VARCHAR(64)     NULL                    COMMENT '航行状态（原始文本）',
    SOG        DECIMAL(6,2)    NULL                    COMMENT '对地航速(节)',
    COG        DECIMAL(6,2)    NULL                    COMMENT '对地航向(度)',
    Heading    SMALLINT        NULL                    COMMENT '船首向(度)',
    ShipType   VARCHAR(32)     NULL                    COMMENT '船型（原始文本）',
    Width      DECIMAL(6,2)    NULL                    COMMENT '船宽(米)',
    Length     DECIMAL(7,2)    NULL                    COMMENT '船长(米)',
    Draught    DECIMAL(5,2)    NULL                    COMMENT '吃水(米)',
    SourceFile VARCHAR(255)    NOT NULL                COMMENT '来源文件名',
    SourceLine INT UNSIGNED    NOT NULL                COMMENT '来源文件中的行号（含表头行）',
    ImportBatch BIGINT UNSIGNED NULL                   COMMENT '导入批次',
    PRIMARY KEY (RawID),
    KEY idx_raw_mmsi (MMSI),
    KEY idx_raw_batch (ImportBatch),
    KEY idx_raw_source (SourceFile, SourceLine)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AIS 原始数据暂存表';

-- ---------------------------------------------------------------------
-- 数据质量问题清单（静态属性冲突、非法 MMSI 等），保留追溯依据
-- ---------------------------------------------------------------------
CREATE TABLE data_quality_issue (
    IssueID    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '问题主键',
    MMSI       VARCHAR(16)     NOT NULL                COMMENT '涉及船舶标识',
    IssueType  VARCHAR(32)     NOT NULL                COMMENT 'STATIC_CONFLICT / INVALID_MMSI / MISSING_VALUE / DUPLICATE_ROW',
    FieldName  VARCHAR(32)     NULL                    COMMENT '冲突字段',
    Detail     VARCHAR(500)    NULL                    COMMENT '冲突取值与计数说明',
    SourceFile VARCHAR(255)    NULL                    COMMENT '来源文件',
    CreatedAt  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间',
    PRIMARY KEY (IssueID),
    KEY idx_issue_mmsi (MMSI),
    KEY idx_issue_type (IssueType)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据质量问题清单';

-- ---------------------------------------------------------------------
-- 被拒绝的原始行（例如 MMSI 不是 9 位数字），保留原文以便复核
-- ---------------------------------------------------------------------
CREATE TABLE rejected_row (
    RejectID   BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '拒绝记录主键',
    BatchID    BIGINT UNSIGNED NOT NULL                COMMENT '所属批次',
    SourceLine INT UNSIGNED    NULL                    COMMENT '来源行号',
    RawContent VARCHAR(500)    NULL                    COMMENT '原始行内容',
    Reason     VARCHAR(255)    NOT NULL                COMMENT '拒绝原因',
    CreatedAt  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间',
    PRIMARY KEY (RejectID),
    KEY idx_reject_batch (BatchID)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='拒绝/隔离数据表';

-- =====================================================================
-- 存储过程：根据“未结束的停靠记录”重算泊位状态
-- =====================================================================
DELIMITER $$
DROP PROCEDURE IF EXISTS sp_refresh_berth_status $$
CREATE PROCEDURE sp_refresh_berth_status(IN p_berth_id INT UNSIGNED)
BEGIN
    DECLARE v_open INT DEFAULT 0;
    SELECT COUNT(*) INTO v_open
      FROM vessel_dock
     WHERE BerthID = p_berth_id AND DepartureTime IS NULL;
    UPDATE berth
       SET Status = IF(v_open > 0, 'OCCUPIED', 'FREE')
     WHERE BerthID = p_berth_id;
END $$
DELIMITER ;

-- =====================================================================
-- 触发器：泊位时段冲突检查 + 泊位状态同步
-- 说明：MySQL 不支持排他约束，重叠区间通过触发器在数据库层强制。
-- =====================================================================
DELIMITER $$

DROP TRIGGER IF EXISTS trg_dock_before_insert $$
CREATE TRIGGER trg_dock_before_insert
BEFORE INSERT ON vessel_dock
FOR EACH ROW
BEGIN
    DECLARE v_cnt INT DEFAULT 0;
    DECLARE v_len DECIMAL(7,2) DEFAULT NULL;

    -- 同一泊位同一时段不得重复分配（区间相交判定）
    SELECT COUNT(*) INTO v_cnt
      FROM vessel_dock d
     WHERE d.BerthID = NEW.BerthID
       AND (NEW.DepartureTime IS NULL OR d.ArrivalTime < NEW.DepartureTime)
       AND (d.DepartureTime IS NULL OR d.DepartureTime > NEW.ArrivalTime);
    IF v_cnt > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'BERTH_CONFLICT: 该泊位在所选时段已被占用';
    END IF;

    -- 同一船舶不得同时处于两个泊位
    SELECT COUNT(*) INTO v_cnt
      FROM vessel_dock d
     WHERE d.MMSI = NEW.MMSI
       AND (NEW.DepartureTime IS NULL OR d.ArrivalTime < NEW.DepartureTime)
       AND (d.DepartureTime IS NULL OR d.DepartureTime > NEW.ArrivalTime);
    IF v_cnt > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'VESSEL_CONFLICT: 该船舶在所选时段已停靠其他泊位';
    END IF;

    -- 船长不得超过泊位最大靠泊能力（演示性业务约束）
    SELECT b.MaxLength INTO v_len FROM berth b WHERE b.BerthID = NEW.BerthID;
    IF v_len IS NOT NULL AND EXISTS (
        SELECT 1 FROM vessel v WHERE v.MMSI = NEW.MMSI AND v.Length IS NOT NULL AND v.Length > v_len
    ) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'BERTH_TOO_SMALL: 船长超过泊位最大靠泊长度';
    END IF;
END $$

DROP TRIGGER IF EXISTS trg_dock_before_update $$
CREATE TRIGGER trg_dock_before_update
BEFORE UPDATE ON vessel_dock
FOR EACH ROW
BEGIN
    DECLARE v_cnt INT DEFAULT 0;

    IF NEW.DepartureTime IS NOT NULL AND NEW.DepartureTime < NEW.ArrivalTime THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'INVALID_TIME: 出港时间不能早于进港时间';
    END IF;

    SELECT COUNT(*) INTO v_cnt
      FROM vessel_dock d
     WHERE d.BerthID = NEW.BerthID
       AND d.DockID <> NEW.DockID
       AND (NEW.DepartureTime IS NULL OR d.ArrivalTime < NEW.DepartureTime)
       AND (d.DepartureTime IS NULL OR d.DepartureTime > NEW.ArrivalTime);
    IF v_cnt > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'BERTH_CONFLICT: 该泊位在所选时段已被占用';
    END IF;

    SELECT COUNT(*) INTO v_cnt
      FROM vessel_dock d
     WHERE d.MMSI = NEW.MMSI
       AND d.DockID <> NEW.DockID
       AND (NEW.DepartureTime IS NULL OR d.ArrivalTime < NEW.DepartureTime)
       AND (d.DepartureTime IS NULL OR d.DepartureTime > NEW.ArrivalTime);
    IF v_cnt > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'VESSEL_CONFLICT: 该船舶在所选时段已停靠其他泊位';
    END IF;
END $$

DROP TRIGGER IF EXISTS trg_dock_after_insert $$
CREATE TRIGGER trg_dock_after_insert
AFTER INSERT ON vessel_dock
FOR EACH ROW
BEGIN
    CALL sp_refresh_berth_status(NEW.BerthID);
END $$

DROP TRIGGER IF EXISTS trg_dock_after_update $$
CREATE TRIGGER trg_dock_after_update
AFTER UPDATE ON vessel_dock
FOR EACH ROW
BEGIN
    CALL sp_refresh_berth_status(NEW.BerthID);
    IF NEW.BerthID <> OLD.BerthID THEN
        CALL sp_refresh_berth_status(OLD.BerthID);
    END IF;
END $$

DROP TRIGGER IF EXISTS trg_dock_after_delete $$
CREATE TRIGGER trg_dock_after_delete
AFTER DELETE ON vessel_dock
FOR EACH ROW
BEGIN
    CALL sp_refresh_berth_status(OLD.BerthID);
END $$

DELIMITER ;
