package com.tongji.ais.mapper;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;
import java.util.Map;

@Mapper
public interface StatsMapper {

    Map<String, Object> overview();

    List<Map<String, Object>> shipTypeDistribution();

    List<Map<String, Object>> sourceDistribution();

    List<Map<String, Object>> tableStats();

    String dbVersion();
}
