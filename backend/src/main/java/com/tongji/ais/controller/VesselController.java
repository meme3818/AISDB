package com.tongji.ais.controller;

import com.tongji.ais.common.ApiResponse;
import com.tongji.ais.common.PageResult;
import com.tongji.ais.dto.VesselForm;
import com.tongji.ais.entity.Vessel;
import com.tongji.ais.service.VesselService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/vessels")
@RequiredArgsConstructor
public class VesselController {

    private final VesselService vesselService;

    @GetMapping
    public ApiResponse<PageResult<Vessel>> list(@RequestParam(defaultValue = "1") int page,
                                                @RequestParam(defaultValue = "10") int size,
                                                @RequestParam(required = false) String mmsi,
                                                @RequestParam(required = false) String shipType,
                                                @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(vesselService.page(page, size, mmsi, shipType, keyword));
    }

    @GetMapping("/types")
    public ApiResponse<List<String>> types() {
        return ApiResponse.ok(vesselService.shipTypes());
    }

    @GetMapping("/{mmsi}")
    public ApiResponse<Vessel> detail(@PathVariable String mmsi) {
        return ApiResponse.ok(vesselService.get(mmsi));
    }

    @PostMapping
    public ApiResponse<Vessel> create(@Valid @RequestBody VesselForm form) {
        return ApiResponse.ok(vesselService.create(form), "船舶档案创建成功");
    }

    @PutMapping("/{mmsi}")
    public ApiResponse<Vessel> update(@PathVariable String mmsi, @Valid @RequestBody VesselForm form) {
        return ApiResponse.ok(vesselService.update(mmsi, form), "船舶档案已更新");
    }

    @DeleteMapping("/{mmsi}")
    public ApiResponse<Void> delete(@PathVariable String mmsi) {
        vesselService.delete(mmsi);
        return ApiResponse.ok(null, "船舶档案已删除");
    }
}
