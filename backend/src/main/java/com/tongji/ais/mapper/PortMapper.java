package com.tongji.ais.mapper;

import com.tongji.ais.entity.BerthOccupancy;
import com.tongji.ais.entity.Port;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface PortMapper {

    List<Port> findAll();

    Port findById(@Param("portId") Integer portId);

    List<BerthOccupancy> findBerthsByPort(@Param("portId") Integer portId);

    List<BerthOccupancy> findAllBerths();

    BerthOccupancy findBerth(@Param("berthId") Integer berthId);
}
