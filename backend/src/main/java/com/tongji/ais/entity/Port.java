package com.tongji.ais.entity;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class Port {
    private Integer portId;
    private String portCode;
    private String portName;
    private String country;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private String dataSource;
    private Integer berthCount;
    private Integer occupiedCount;
}
