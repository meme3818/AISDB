package com.tongji.ais.service;

import com.tongji.ais.common.BizException;
import com.tongji.ais.dto.TrackResponse;
import com.tongji.ais.entity.TrackPoint;
import com.tongji.ais.entity.Vessel;
import com.tongji.ais.mapper.TrackMapper;
import com.tongji.ais.mapper.VesselMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class TrackService {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
    private static final int MAX_POINTS = 20000;

    private final TrackMapper trackMapper;
    private final VesselMapper vesselMapper;

    @Value("${app.data.track-source}")
    private String trackSource;

    @Value("${app.data.simulated:false}")
    private boolean simulated;

    public TrackResponse query(String mmsi, LocalDateTime start, LocalDateTime end,
                               int gapMinutes, double maxJumpKm) {
        if (mmsi == null || !mmsi.matches("\\d{9}")) {
            throw new BizException(400, "MMSI 必须为 9 位数字");
        }
        if (start == null || end == null) {
            throw new BizException(400, "开始时间和结束时间不能为空");
        }
        if (!start.isBefore(end)) {
            throw new BizException(400, "开始时间必须早于结束时间");
        }
        if (Duration.between(start, end).toDays() > 31) {
            throw new BizException(400, "查询时间范围不能超过 31 天");
        }
        Vessel vessel = vesselMapper.findByMmsi(mmsi);
        if (vessel == null) {
            throw new BizException(404, "船舶档案不存在: " + mmsi);
        }

        List<TrackPoint> points = trackMapper.findByMmsiAndRange(mmsi, start, end, MAX_POINTS);

        TrackResponse resp = new TrackResponse();
        resp.setMmsi(mmsi);
        resp.setShipName(vessel.getShipName());
        resp.setShipType(vessel.getShipType());
        resp.setStart(start.format(FMT));
        resp.setEnd(end.format(FMT));
        resp.setGapMinutes(gapMinutes);
        resp.setMaxJumpKm(maxJumpKm);
        resp.setSimulated(simulated);
        resp.setSource(trackSource);
        resp.setPoints(points);
        resp.setPointCount(points.size());

        if (points.isEmpty()) {
            resp.setSegments(List.of());
            resp.setWarning("该时间范围内没有轨迹点，请调整时间范围或确认该船是否有 AIS 记录");
            return resp;
        }

        // 距离与航速统计
        double distance = 0;
        double maxSog = 0;
        double sogSum = 0;
        int sogCount = 0;
        List<int[]> segments = new ArrayList<>();
        int segStart = 0;

        for (int i = 0; i < points.size(); i++) {
            TrackPoint p = points.get(i);
            if (p.getSog() != null) {
                sogSum += p.getSog().doubleValue();
                sogCount++;
                maxSog = Math.max(maxSog, p.getSog().doubleValue());
            }
            if (i == 0) {
                continue;
            }
            TrackPoint prev = points.get(i - 1);
            double d = haversineKm(prev.getLatitude().doubleValue(), prev.getLongitude().doubleValue(),
                    p.getLatitude().doubleValue(), p.getLongitude().doubleValue());
            long gapSec = Duration.between(prev.getTs(), p.getTs()).getSeconds();
            distance += d;
            boolean gapTooLong = gapSec > gapMinutes * 60L;
            boolean jumpTooFar = gapSec > 0 && d > maxJumpKm;
            boolean speedTooHigh = gapSec > 0 && (d / (gapSec / 3600.0)) > 60.0;
            if (gapTooLong || jumpTooFar || speedTooHigh) {
                segments.add(new int[]{segStart, i - 1});
                segStart = i;
            }
        }
        segments.add(new int[]{segStart, points.size() - 1});

        TrackPoint first = points.get(0);
        TrackPoint last = points.get(points.size() - 1);
        resp.setSegments(segments);
        resp.setSegmentCount(segments.size());
        resp.setDistanceKm(round(distance, 2));
        resp.setAvgSog(sogCount == 0 ? 0 : round(sogSum / sogCount, 2));
        resp.setMaxSog(round(maxSog, 2));
        resp.setDurationMinutes(Duration.between(first.getTs(), last.getTs()).toMinutes());
        if (segments.size() > 1) {
            resp.setWarning("检测到 " + (segments.size() - 1)
                    + " 处时间间隔过大或位置跳变，折线已分段绘制，避免误画连续路径");
        }
        if (points.size() >= MAX_POINTS) {
            resp.setWarning("结果超过 " + MAX_POINTS + " 个点，仅返回前 " + MAX_POINTS + " 条，请缩小时间范围");
        }
        return resp;
    }

    public List<Map<String, Object>> topVessels(int limit) {
        return trackMapper.topVessels(Math.min(Math.max(limit, 1), 200));
    }

    public Map<String, Object> rangeOf(String mmsi) {
        return trackMapper.rangeOf(mmsi);
    }

    public static double haversineKm(double lat1, double lon1, double lat2, double lon2) {
        final double R = 6371.0088;
        double dLat = Math.toRadians(lat2 - lat1);
        double dLon = Math.toRadians(lon2 - lon1);
        double a = Math.sin(dLat / 2) * Math.sin(dLat / 2)
                + Math.cos(Math.toRadians(lat1)) * Math.cos(Math.toRadians(lat2))
                * Math.sin(dLon / 2) * Math.sin(dLon / 2);
        return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
    }

    private static double round(double v, int digits) {
        double f = Math.pow(10, digits);
        return Math.round(v * f) / f;
    }
}
