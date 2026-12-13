package com.tongji.ais.dto;

import com.fasterxml.jackson.annotation.JsonFormat;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import lombok.Data;

import java.time.LocalDateTime;

@Data
public class DockRequest {
    @NotBlank(message = "MMSI 不能为空")
    @Pattern(regexp = "^[0-9]{9}$", message = "MMSI 必须为 9 位数字")
    private String mmsi;

    @NotNull(message = "泊位不能为空")
    private Integer berthId;

    /** 进港时间；为空时取当前时间 */
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime arrivalTime;

    private String note;
}
