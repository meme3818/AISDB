-- =====================================================================
-- 03_views.sql
-- 统计与联查视图：页面聚合数字与 SQL 口径保持一致
-- =====================================================================
USE ais_monitor;

-- 泊位占用视图：以“未结束的停靠记录”为准计算当前占用
CREATE OR REPLACE VIEW v_berth_occupancy AS
SELECT b.BerthID,
       b.PortID,
       p.PortCode,
       p.PortName,
       b.BerthName,
       b.MaxLength,
       b.MaxWidth,
       b.Status                                   AS StoredStatus,
       CASE WHEN d.DockID IS NULL THEN 'FREE' ELSE 'OCCUPIED' END AS CalcStatus,
       d.DockID,
       d.MMSI,
       v.ShipName,
       v.Length                                   AS VesselLength,
       d.ArrivalTime
  FROM berth b
  JOIN port p ON p.PortID = b.PortID
  LEFT JOIN vessel_dock d
         ON d.BerthID = b.BerthID AND d.DepartureTime IS NULL
  LEFT JOIN vessel v ON v.MMSI = d.MMSI;

-- 停靠事件明细视图
CREATE OR REPLACE VIEW v_dock_detail AS
SELECT d.DockID,
       d.MMSI,
       v.ShipName,
       v.ShipType,
       d.BerthID,
       b.BerthName,
       p.PortID,
       p.PortName,
       p.PortCode,
       d.ArrivalTime,
       d.DepartureTime,
       CASE WHEN d.DepartureTime IS NULL THEN 'IN_PORT' ELSE 'DEPARTED' END AS DockState,
       d.DataSource,
       d.Note
  FROM vessel_dock d
  JOIN vessel v ON v.MMSI = d.MMSI
  JOIN berth b ON b.BerthID = d.BerthID
  JOIN port p ON p.PortID = b.PortID;

-- 船舶轨迹概要视图（仅含有轨迹点的船舶）
CREATE OR REPLACE VIEW v_vessel_track_summary AS
SELECT v.MMSI,
       v.ShipName,
       v.ShipType,
       v.Length,
       v.DataSource,
       COUNT(t.TrackID) AS PointCount,
       MIN(t.Ts)        AS FirstTs,
       MAX(t.Ts)        AS LastTs
  FROM vessel v
  JOIN track_point t ON t.MMSI = v.MMSI
 GROUP BY v.MMSI, v.ShipName, v.ShipType, v.Length, v.DataSource;

-- 数据总览视图
CREATE OR REPLACE VIEW v_data_overview AS
SELECT (SELECT COUNT(*) FROM vessel)                               AS VesselCount,
       (SELECT COUNT(*) FROM vessel WHERE DataSource = 'KAGGLE_AIS_CSV') AS VesselFromCsv,
       (SELECT COUNT(*) FROM vessel WHERE DataSource = 'NOAA_AIS')       AS VesselFromNoaa,
       (SELECT COUNT(*) FROM track_point)                          AS TrackPointCount,
       (SELECT COUNT(DISTINCT MMSI) FROM track_point)              AS TrackVesselCount,
       (SELECT COUNT(*) FROM ais_raw)                              AS RawRowCount,
       (SELECT COUNT(*) FROM port)                                 AS PortCount,
       (SELECT COUNT(*) FROM berth)                                AS BerthCount,
       (SELECT COUNT(*) FROM vessel_dock WHERE DepartureTime IS NULL) AS ActiveDockCount,
       (SELECT COUNT(*) FROM import_batch WHERE Status = 'SUCCESS') AS BatchCount,
       (SELECT COUNT(*) FROM rejected_row)                         AS RejectedCount,
       (SELECT COUNT(*) FROM data_quality_issue)                   AS QualityIssueCount;
