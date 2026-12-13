-- =====================================================================
-- 02_seed_ports.sql
-- 港口/泊位基础数据（演示数据，Data source = DEMO_SEED）
-- 说明：港口名称、UN/LOCODE 与参考坐标为公开资料；
--       泊位名称与最大靠泊尺度为本系统设定的演示数据。
-- 脚本可重复执行（按 UN/LOCODE 与 (PortID, BerthName) 幂等）。
-- =====================================================================
USE ais_monitor;

INSERT INTO port (PortCode, PortName, Country, Latitude, Longitude, DataSource) VALUES
 ('USLAX', '洛杉矶港', '美国', 33.740500, -118.277500, 'DEMO_SEED'),
 ('USLGB', '长滩港',   '美国', 33.754200, -118.216500, 'DEMO_SEED'),
 ('USOAK', '奥克兰港', '美国', 37.795500, -122.279000, 'DEMO_SEED'),
 ('USSEA', '西雅图港', '美国', 47.604300, -122.338700, 'DEMO_SEED'),
 ('USHOU', '休斯敦港', '美国', 29.730000,  -95.270000, 'DEMO_SEED'),
 ('USNYC', '纽约-新泽西港', '美国', 40.669000, -74.045000, 'DEMO_SEED'),
 ('USSAV', '萨凡纳港', '美国', 32.080900,  -81.090000, 'DEMO_SEED'),
 ('USNOL', '新奥尔良港', '美国', 29.930000, -90.060000, 'DEMO_SEED')
AS new
ON DUPLICATE KEY UPDATE
    PortName  = new.PortName,
    Country   = new.Country,
    Latitude  = new.Latitude,
    Longitude = new.Longitude,
    DataSource = new.DataSource;

-- 每个港口 3 个泊位（重复执行时忽略已存在的泊位）
INSERT IGNORE INTO berth (PortID, BerthName, MaxLength, MaxWidth, DataSource)
SELECT p.PortID, t.BerthName, t.MaxLength, t.MaxWidth, 'DEMO_SEED'
  FROM port p
  JOIN (
        SELECT 'USLAX' AS PortCode, '1号泊位' AS BerthName, 380.00 AS MaxLength, 55.00 AS MaxWidth UNION ALL
        SELECT 'USLAX', '2号泊位', 300.00, 45.00 UNION ALL
        SELECT 'USLAX', '3号泊位', 250.00, 40.00 UNION ALL
        SELECT 'USLGB', 'A泊位',   400.00, 60.00 UNION ALL
        SELECT 'USLGB', 'B泊位',   340.00, 50.00 UNION ALL
        SELECT 'USLGB', 'C泊位',   220.00, 35.00 UNION ALL
        SELECT 'USOAK', '1号泊位', 320.00, 48.00 UNION ALL
        SELECT 'USOAK', '2号泊位', 260.00, 40.00 UNION ALL
        SELECT 'USOAK', '3号泊位', 180.00, 30.00 UNION ALL
        SELECT 'USSEA', '1号泊位', 300.00, 45.00 UNION ALL
        SELECT 'USSEA', '2号泊位', 240.00, 38.00 UNION ALL
        SELECT 'USSEA', '3号泊位', 160.00, 28.00 UNION ALL
        SELECT 'USHOU', '1号泊位', 300.00, 45.00 UNION ALL
        SELECT 'USHOU', '2号泊位', 250.00, 40.00 UNION ALL
        SELECT 'USHOU', '3号泊位', 200.00, 32.00 UNION ALL
        SELECT 'USNYC', '1号泊位', 340.00, 50.00 UNION ALL
        SELECT 'USNYC', '2号泊位', 280.00, 42.00 UNION ALL
        SELECT 'USNYC', '3号泊位', 200.00, 32.00 UNION ALL
        SELECT 'USSAV', '1号泊位', 320.00, 48.00 UNION ALL
        SELECT 'USSAV', '2号泊位', 260.00, 40.00 UNION ALL
        SELECT 'USSAV', '3号泊位', 180.00, 30.00 UNION ALL
        SELECT 'USNOL', '1号泊位', 250.00, 40.00 UNION ALL
        SELECT 'USNOL', '2号泊位', 200.00, 32.00 UNION ALL
        SELECT 'USNOL', '3号泊位', 150.00, 25.00
       ) t ON t.PortCode = p.PortCode;

-- 说明：泊位为演示种子数据，已存在时忽略；如需调整尺寸，请直接 UPDATE 或先清理后重建。
