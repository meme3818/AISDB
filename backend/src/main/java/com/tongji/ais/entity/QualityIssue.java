package com.tongji.ais.entity;

import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.time.LocalDateTime;

@Data
public class QualityIssue {
    private Long issueId;
    private String mmsi;
    private String issueType;
    private String fieldName;
    private String detail;
    private String sourceFile;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime createdAt;
}
