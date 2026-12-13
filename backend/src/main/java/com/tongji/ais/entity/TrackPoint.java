package com.tongji.ais.entity;

import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class TrackPoint {
    private Long trackId;
    private String mmsi;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime ts;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private BigDecimal sog;
    private BigDecimal cog;
    private Integer heading;
    private String navStatus;
    private Long sourceBatch;
    private Integer sourceRow;
}
