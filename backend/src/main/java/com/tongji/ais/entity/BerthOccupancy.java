package com.tongji.ais.entity;

import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class BerthOccupancy {
    private Integer berthId;
    private Integer portId;
    private String portCode;
    private String portName;
    private String berthName;
    private BigDecimal maxLength;
    private BigDecimal maxWidth;
    private String storedStatus;
    private String calcStatus;
    private Long dockId;
    private String mmsi;
    private String shipName;
    private BigDecimal vesselLength;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime arrivalTime;
}
