package com.tongji.ais.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import lombok.Data;

import java.math.BigDecimal;

@Data
public class VesselForm {
    @NotBlank(message = "MMSI 不能为空")
    @Pattern(regexp = "^[0-9]{9}$", message = "MMSI 必须为 9 位数字")
    private String mmsi;

    @Size(max = 64, message = "船名长度不能超过 64")
    private String shipName;

    @Size(max = 10, message = "IMO 长度不能超过 10")
    private String imo;

    @Size(max = 16, message = "呼号长度不能超过 16")
    private String callSign;

    @Size(max = 32, message = "船型长度不能超过 32")
    private String shipType;

    @DecimalMin(value = "0.1", message = "船长必须大于 0")
    @DecimalMax(value = "500", message = "船长不能超过 500 米")
    private BigDecimal length;

    @DecimalMin(value = "0.1", message = "船宽必须大于 0")
    @DecimalMax(value = "100", message = "船宽不能超过 100 米")
    private BigDecimal width;

    @DecimalMin(value = "0", message = "吃水不能为负")
    @DecimalMax(value = "40", message = "吃水不能超过 40 米")
    private BigDecimal draft;
}
