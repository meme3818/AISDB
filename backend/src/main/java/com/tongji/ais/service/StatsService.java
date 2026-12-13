package com.tongji.ais.service;

import com.tongji.ais.mapper.AdminMapper;
import com.tongji.ais.mapper.StatsMapper;
import com.tongji.ais.mapper.TrackMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class StatsService {

    private final StatsMapper statsMapper;
    private final AdminMapper adminMapper;
    private final TrackMapper trackMapper;

    @Value("${app.data.track-source}")
    private String trackSource;

    @Value("${app.data.simulated:false}")
    private boolean simulated;

    @Value("${app.data.description}")
    private String dataDescription;

    public Map<String, Object> overview() {
        return statsMapper.overview();
    }

    public List<Map<String, Object>> shipTypes() {
        return statsMapper.shipTypeDistribution();
    }

    public List<Map<String, Object>> sources() {
        return statsMapper.sourceDistribution();
    }

    public List<Map<String, Object>> pointsByHour() {
        return trackMapper.pointsByHour();
    }

    public Map<String, Object> systemInfo() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("dbVersion", statsMapper.dbVersion());
        m.put("serverTime", LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")));
        m.put("tables", statsMapper.tableStats());
        m.put("batches", adminMapper.findBatches().size());
        m.put("trackSource", trackSource);
        m.put("simulated", simulated);
        m.put("dataDescription", dataDescription);
        m.put("timezone", "UTC（轨迹时间）/ 本地时间（停靠登记）");
        return m;
    }

    public List<Map<String, Object>> tableStats() {
        return statsMapper.tableStats();
    }
}
