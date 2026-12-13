package com.tongji.ais.mapper;

import com.tongji.ais.entity.ImportBatch;
import com.tongji.ais.entity.QualityIssue;
import com.tongji.ais.entity.RejectedRow;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;
import java.util.Map;

@Mapper
public interface AdminMapper {

    List<ImportBatch> findBatches();

    List<QualityIssue> findIssues(@Param("type") String type,
                                  @Param("offset") int offset,
                                  @Param("size") int size);

    long countIssues(@Param("type") String type);

    List<Map<String, Object>> issueTypeCounts();

    List<RejectedRow> findRejects(@Param("limit") int limit);
}
