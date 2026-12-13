package com.tongji.ais.controller;

import com.tongji.ais.common.ApiResponse;
import com.tongji.ais.entity.BerthOccupancy;
import com.tongji.ais.entity.Port;
import com.tongji.ais.service.PortService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class PortController {

    private final PortService portService;

    @GetMapping("/ports")
    public ApiResponse<List<Port>> ports() {
        return ApiResponse.ok(portService.ports());
    }

    @GetMapping("/ports/{portId}")
    public ApiResponse<Port> port(@PathVariable Integer portId) {
        return ApiResponse.ok(portService.port(portId));
    }

    @GetMapping("/ports/{portId}/berths")
    public ApiResponse<List<BerthOccupancy>> berths(@PathVariable Integer portId) {
        return ApiResponse.ok(portService.berths(portId));
    }

    @GetMapping("/berths")
    public ApiResponse<List<BerthOccupancy>> allBerths() {
        return ApiResponse.ok(portService.berths(null));
    }

    @GetMapping("/berths/{berthId}")
    public ApiResponse<BerthOccupancy> berth(@PathVariable Integer berthId) {
        return ApiResponse.ok(portService.berth(berthId));
    }
}
