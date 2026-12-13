package com.tongji.ais.controller;

import com.tongji.ais.common.ApiResponse;
import com.tongji.ais.dto.TrackResponse;
import com.tongji.ais.service.TrackService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/tracks")
@RequiredArgsConstructor
public class TrackController {

    private final TrackService trackService;

    /**
     * 按船舶与时间范围查询轨迹。返回点位按观测时间升序，并给出分段结果。
     */
    @GetMapping
    public ApiResponse<TrackResponse> query(
            @RequestParam String mmsi,
            @RequestParam @DateTimeFormat(pattern = "yyyy-MM-dd HH:mm:ss") LocalDateTime start,
            @RequestParam @DateTimeFormat(pattern = "yyyy-MM-dd HH:mm:ss") LocalDateTime end,
            @RequestParam(defaultValue = "30") int gapMinutes,
            @RequestParam(defaultValue = "100") double maxJumpKm) {
        return ApiResponse.ok(trackService.query(mmsi, start, end, gapMinutes, maxJumpKm));
    }

    @GetMapping("/top-vessels")
    public ApiResponse<List<Map<String, Object>>> topVessels(@RequestParam(defaultValue = "30") int limit) {
        return ApiResponse.ok(trackService.topVessels(limit));
    }

    @GetMapping("/range")
    public ApiResponse<Map<String, Object>> range(@RequestParam String mmsi) {
        return ApiResponse.ok(trackService.rangeOf(mmsi));
    }
}
