-- =====================================================================
-- 90_constraint_tests.sql
-- 完整性约束验证脚本。脚本故意制造违规数据，预期每项都被数据库拒绝。
-- 执行方式（保留全部错误输出作为证据）：
--   mysql --force ... < 90_constraint_tests.sql
-- 说明：每项测试前打印编号，测试后清理测试数据，脚本可重复执行。
-- =====================================================================
USE ais_monitor;
SET NAMES utf8mb4;

-- 选取测试用船舶（当前未停靠）与空泊位
SET @v1 := (SELECT v.MMSI FROM vessel v
             WHERE v.DataSource='NOAA_AIS' AND v.Length BETWEEN 120 AND 200
               AND NOT EXISTS (SELECT 1 FROM vessel_dock d WHERE d.MMSI=v.MMSI AND d.DepartureTime IS NULL)
             ORDER BY v.MMSI LIMIT 1);
SET @v2 := (SELECT v.MMSI FROM vessel v
             WHERE v.DataSource='NOAA_AIS' AND v.Length BETWEEN 120 AND 200 AND v.MMSI <> @v1
               AND NOT EXISTS (SELECT 1 FROM vessel_dock d WHERE d.MMSI=v.MMSI AND d.DepartureTime IS NULL)
             ORDER BY v.MMSI DESC LIMIT 1);
SET @b1 := (SELECT b.BerthID FROM berth b
             LEFT JOIN vessel_dock d ON d.BerthID=b.BerthID AND d.DepartureTime IS NULL
            WHERE d.DockID IS NULL AND b.MaxLength >= 200 ORDER BY b.BerthID LIMIT 1);
SET @b2 := (SELECT b.BerthID FROM berth b
             LEFT JOIN vessel_dock d ON d.BerthID=b.BerthID AND d.DepartureTime IS NULL
            WHERE d.DockID IS NULL AND b.BerthID <> @b1 AND b.MaxLength >= 200 ORDER BY b.BerthID LIMIT 1);
SET @b3 := (SELECT b.BerthID FROM berth b WHERE b.MaxLength = (SELECT MIN(MaxLength) FROM berth) LIMIT 1);

DELETE FROM vessel_dock WHERE Note LIKE 'CONSTRAINT-TEST%';

SELECT '------------------------------------------------------------' AS '';
SELECT 'T1 正常靠泊（预期成功，作为后续冲突测试的基准）' AS test_case;
INSERT INTO vessel_dock (MMSI, BerthID, ArrivalTime, DepartureTime, DataSource, Note)
VALUES (@v1, @b1, '2023-06-01 08:00:00', NULL, 'DEMO', 'CONSTRAINT-TEST-1');
SELECT DockID, MMSI, BerthID, ArrivalTime INTO @dock1, @dv1, @db1, @da1
  FROM vessel_dock WHERE Note = 'CONSTRAINT-TEST-1' LIMIT 1;

SELECT 'T2 同一泊位同一时段重复分配（预期被触发器 BERTH_CONFLICT 拒绝）' AS test_case;
INSERT INTO vessel_dock (MMSI, BerthID, ArrivalTime, DepartureTime, DataSource, Note)
VALUES (@v2, @b1, '2023-06-01 09:00:00', NULL, 'DEMO', 'CONSTRAINT-TEST-2');

SELECT 'T3 同一船舶同时停靠两个泊位（预期被触发器 VESSEL_CONFLICT 拒绝）' AS test_case;
INSERT INTO vessel_dock (MMSI, BerthID, ArrivalTime, DepartureTime, DataSource, Note)
VALUES (@v1, @b2, '2023-06-01 09:00:00', NULL, 'DEMO', 'CONSTRAINT-TEST-3');

SELECT 'T4 出港时间早于进港时间（预期被触发器 INVALID_TIME 拒绝）' AS test_case;
UPDATE vessel_dock SET DepartureTime = '2023-06-01 07:00:00' WHERE DockID = @dock1;

SELECT 'T5 船长超过泊位最大靠泊长度（预期被触发器 BERTH_TOO_SMALL 拒绝）' AS test_case;
INSERT INTO vessel_dock (MMSI, BerthID, ArrivalTime, DepartureTime, DataSource, Note)
SELECT MMSI, @b3, '2023-06-01 10:00:00', NULL, 'DEMO', 'CONSTRAINT-TEST-5'
  FROM vessel WHERE DataSource='NOAA_AIS' AND Length > 300 ORDER BY Length DESC LIMIT 1;

SELECT 'T6 清理测试靠泊记录（预期成功）' AS test_case;
DELETE FROM vessel_dock WHERE Note LIKE 'CONSTRAINT-TEST%';

SELECT 'T7 轨迹点引用不存在的船舶（预期被外键 fk_track_vessel 拒绝）' AS test_case;
INSERT INTO track_point (MMSI, Ts, Latitude, Longitude, SOG, COG)
VALUES ('999999999', '2023-06-01 10:00:00', 33.7, -118.2, 10, 90);

SELECT 'T8 纬度超出 [-90,90]（预期被 CHECK 约束拒绝）' AS test_case;
INSERT INTO track_point (MMSI, Ts, Latitude, Longitude)
VALUES (@v1, '2023-06-01 10:00:01', 95.0, -118.2);

SELECT 'T9 经度超出 [-180,180]（预期被 CHECK 约束拒绝）' AS test_case;
INSERT INTO track_point (MMSI, Ts, Latitude, Longitude)
VALUES (@v1, '2023-06-01 10:00:02', 33.7, 200.0);

SELECT 'T10 航速超出允许范围（预期被 CHECK 约束拒绝）' AS test_case;
INSERT INTO track_point (MMSI, Ts, Latitude, Longitude, SOG)
VALUES (@v1, '2023-06-01 10:00:03', 33.7, -118.2, 999);

SELECT 'T11 重复主键：重复插入同一 MMSI 的船舶档案（预期被主键拒绝）' AS test_case;
INSERT INTO vessel (MMSI, ShipName, DataSource, Quality) VALUES (@v1, 'DUPLICATE', 'MANUAL', 'PROVISIONAL');

SELECT 'T12 非法 MMSI：非 9 位数字（预期被 CHECK 约束拒绝）' AS test_case;
INSERT INTO vessel (MMSI, ShipName, DataSource, Quality) VALUES ('12345', 'BAD-MMSI', 'MANUAL', 'PROVISIONAL');

SELECT 'T13 删除仍有轨迹点的船舶（预期被外键 fk_track_vessel 拒绝）' AS test_case;
DELETE FROM vessel WHERE MMSI = @v1;

SELECT 'T14 重复轨迹点：同船同一观测时间（预期被唯一键 idx_track_mmsi_ts 拒绝）' AS test_case;
INSERT INTO track_point (MMSI, Ts, Latitude, Longitude)
SELECT MMSI, Ts, Latitude, Longitude FROM track_point WHERE MMSI = @v1 ORDER BY Ts LIMIT 1;

SELECT 'T15 泊位状态与未结束停靠记录一致性检查（预期 0 行不一致）' AS test_case;
SELECT b.BerthID, b.Status AS StoredStatus,
       CASE WHEN d.DockID IS NULL THEN 'FREE' ELSE 'OCCUPIED' END AS CalcStatus
  FROM berth b
  LEFT JOIN vessel_dock d ON d.BerthID = b.BerthID AND d.DepartureTime IS NULL
 WHERE b.Status <> CASE WHEN d.DockID IS NULL THEN 'FREE' ELSE 'OCCUPIED' END;

SELECT '约束测试执行完毕：以上 T2/T3/T4/T5/T7/T8/T9/T10/T11/T12/T13/T14 应全部报错，T15 应为空' AS summary;
