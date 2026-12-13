package com.tongji.ais.controller;

import com.tongji.ais.common.ApiResponse;
import com.tongji.ais.dto.DockRequest;
import com.tongji.ais.entity.DockDetail;
import com.tongji.ais.service.DockService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/docks")
@RequiredArgsConstructor
public class DockController {

    private final DockService dockService;

    @GetMapping
    public ApiResponse<List<DockDetail>> list(@RequestParam(required = false) Boolean active,
                                              @RequestParam(required = false) Integer portId,
                                              @RequestParam(defaultValue = "50") int limit) {
        return ApiResponse.ok(dockService.list(active, portId, limit));
    }

    @GetMapping("/{dockId}")
    public ApiResponse<DockDetail> detail(@PathVariable Long dockId) {
        return ApiResponse.ok(dockService.get(dockId));
    }

    @PostMapping
    public ApiResponse<DockDetail> dock(@Valid @RequestBody DockRequest req) {
        return ApiResponse.ok(dockService.dock(req), "靠泊登记成功");
    }

    @PostMapping("/{dockId}/departure")
    public ApiResponse<DockDetail> depart(@PathVariable Long dockId) {
        return ApiResponse.ok(dockService.depart(dockId), "离港登记成功");
    }
}
