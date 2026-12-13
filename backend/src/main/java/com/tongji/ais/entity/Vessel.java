package com.tongji.ais.entity;

import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class Vessel {
    private String mmsi;
    private String shipName;
    private String imo;
    private String callSign;
    private String shipType;
    private BigDecimal length;
    private BigDecimal width;
    private BigDecimal draft;
    private String dataSource;
    private String quality;
    private String remark;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime createdAt;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime updatedAt;

    /** 关联轨迹点数（列表查询时附带，便于说明删除限制） */
    private Long trackCount;
    private Long dockCount;
}
