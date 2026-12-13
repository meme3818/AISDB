package com.tongji.ais.service;

import com.tongji.ais.common.BizException;
import com.tongji.ais.entity.BerthOccupancy;
import com.tongji.ais.entity.Port;
import com.tongji.ais.mapper.PortMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class PortService {

    private final PortMapper portMapper;

    public List<Port> ports() {
        return portMapper.findAll();
    }

    public Port port(Integer portId) {
        Port p = portMapper.findById(portId);
        if (p == null) {
            throw new BizException(404, "港口不存在: " + portId);
        }
        return p;
    }

    public List<BerthOccupancy> berths(Integer portId) {
        if (portId == null) {
            return portMapper.findAllBerths();
        }
        return portMapper.findBerthsByPort(portId);
    }

    public BerthOccupancy berth(Integer berthId) {
        BerthOccupancy b = portMapper.findBerth(berthId);
        if (b == null) {
            throw new BizException(404, "泊位不存在: " + berthId);
        }
        return b;
    }
}
