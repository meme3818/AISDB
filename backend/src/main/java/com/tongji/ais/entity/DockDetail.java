package com.tongji.ais.entity;

import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.time.LocalDateTime;

@Data
public class DockDetail {
    private Long dockId;
    private String mmsi;
    private String shipName;
    private String shipType;
    private Integer berthId;
    private String berthName;
    private Integer portId;
    private String portName;
    private String portCode;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime arrivalTime;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime departureTime;
    private String dockState;
    private String dataSource;
    private String note;
}
