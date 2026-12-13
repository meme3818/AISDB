package com.tongji.ais.mapper;

import com.tongji.ais.entity.DockDetail;
import com.tongji.ais.entity.VesselDock;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.time.LocalDateTime;
import java.util.List;

@Mapper
public interface DockMapper {

    List<DockDetail> findDocks(@Param("active") Boolean active,
                               @Param("portId") Integer portId,
                               @Param("limit") int limit);

    DockDetail findById(@Param("dockId") Long dockId);

    int insert(VesselDock dock);

    int depart(@Param("dockId") Long dockId,
               @Param("departureTime") LocalDateTime departureTime);

    long countActiveByBerth(@Param("berthId") Integer berthId);

    long countActiveByVessel(@Param("mmsi") String mmsi);

    long countAll();
}
