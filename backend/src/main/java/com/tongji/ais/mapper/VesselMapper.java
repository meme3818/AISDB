package com.tongji.ais.mapper;

import com.tongji.ais.entity.Vessel;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;
import java.util.Map;

@Mapper
public interface VesselMapper {

    List<Vessel> findPage(@Param("mmsi") String mmsi,
                          @Param("shipType") String shipType,
                          @Param("keyword") String keyword,
                          @Param("offset") int offset,
                          @Param("size") int size);

    long count(@Param("mmsi") String mmsi,
               @Param("shipType") String shipType,
               @Param("keyword") String keyword);

    Vessel findByMmsi(@Param("mmsi") String mmsi);

    int insert(Vessel vessel);

    int update(Vessel vessel);

    int delete(@Param("mmsi") String mmsi);

    List<String> listShipTypes();

    List<Map<String, Object>> countByType();

    List<Map<String, Object>> countBySource();
}
