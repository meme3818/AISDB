package com.tongji.ais.dto;

import com.tongji.ais.entity.TrackPoint;
import lombok.Data;

import java.util.List;

@Data
public class TrackResponse {
    private String mmsi;
    private String shipName;
    private String shipType;
    private String start;
    private String end;
    private int pointCount;
    private int segmentCount;
    private double distanceKm;
    private double avgSog;
    private double maxSog;
    private long durationMinutes;
    private int gapMinutes;
    private double maxJumpKm;
    private boolean simulated;
    private String source;
    private String warning;
    private List<TrackPoint> points;
    /** 分段：每段是 points 的下标区间 [startIdx, endIdx] */
    private List<int[]> segments;
}
