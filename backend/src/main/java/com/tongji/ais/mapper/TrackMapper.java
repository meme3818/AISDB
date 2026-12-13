package com.tongji.ais.mapper;

import com.tongji.ais.entity.TrackPoint;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

@Mapper
public interface TrackMapper {

    List<TrackPoint> findByMmsiAndRange(@Param("mmsi") String mmsi,
                                        @Param("start") LocalDateTime start,
                                        @Param("end") LocalDateTime end,
                                        @Param("limit") int limit);

    List<Map<String, Object>> topVessels(@Param("limit") int limit);

    List<Map<String, Object>> pointsByHour();

    Map<String, Object> rangeOf(@Param("mmsi") String mmsi);
}
