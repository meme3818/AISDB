package com.tongji.ais.entity;

import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.time.LocalDateTime;

@Data
public class ImportBatch {
    private Long batchId;
    private String batchName;
    private String sourceFile;
    private String fileSha256;
    private Integer totalRows;
    private Integer successRows;
    private Integer rejectedRows;
    private String status;
    private String note;
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    private LocalDateTime importedAt;
}
