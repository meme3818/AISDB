package com.tongji.ais.controller;

import com.tongji.ais.common.ApiResponse;
import com.tongji.ais.service.StatsService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class StatsController {

    private final StatsService statsService;

    @GetMapping("/stats/overview")
    public ApiResponse<Map<String, Object>> overview() {
        return ApiResponse.ok(statsService.overview());
    }

    @GetMapping("/stats/ship-types")
    public ApiResponse<List<Map<String, Object>>> shipTypes() {
        return ApiResponse.ok(statsService.shipTypes());
    }

    @GetMapping("/stats/sources")
    public ApiResponse<List<Map<String, Object>>> sources() {
        return ApiResponse.ok(statsService.sources());
    }

    @GetMapping("/stats/points-by-hour")
    public ApiResponse<List<Map<String, Object>>> pointsByHour() {
        return ApiResponse.ok(statsService.pointsByHour());
    }

    @GetMapping("/system/info")
    public ApiResponse<Map<String, Object>> systemInfo() {
        return ApiResponse.ok(statsService.systemInfo());
    }
}
