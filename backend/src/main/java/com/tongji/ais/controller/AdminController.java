package com.tongji.ais.controller;

import com.tongji.ais.common.ApiResponse;
import com.tongji.ais.common.PageResult;
import com.tongji.ais.entity.ImportBatch;
import com.tongji.ais.entity.QualityIssue;
import com.tongji.ais.entity.RejectedRow;
import com.tongji.ais.mapper.AdminMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@RequiredArgsConstructor
public class AdminController {

    private final AdminMapper adminMapper;

    @GetMapping("/batches")
    public ApiResponse<List<ImportBatch>> batches() {
        return ApiResponse.ok(adminMapper.findBatches());
    }

    @GetMapping("/issues")
    public ApiResponse<PageResult<QualityIssue>> issues(@RequestParam(required = false) String type,
                                                        @RequestParam(defaultValue = "1") int page,
                                                        @RequestParam(defaultValue = "20") int size) {
        int p = Math.max(page, 1);
        int s = Math.min(Math.max(size, 1), 200);
        long total = adminMapper.countIssues(type);
        List<QualityIssue> list = adminMapper.findIssues(type, (p - 1) * s, s);
        return ApiResponse.ok(new PageResult<>(total, p, s, list));
    }

    @GetMapping("/issue-types")
    public ApiResponse<List<Map<String, Object>>> issueTypes() {
        return ApiResponse.ok(adminMapper.issueTypeCounts());
    }

    @GetMapping("/rejects")
    public ApiResponse<List<RejectedRow>> rejects(@RequestParam(defaultValue = "20") int limit) {
        return ApiResponse.ok(adminMapper.findRejects(Math.min(Math.max(limit, 1), 200)));
    }
}
