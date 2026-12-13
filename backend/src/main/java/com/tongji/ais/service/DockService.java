package com.tongji.ais.service;

import com.tongji.ais.common.BizException;
import com.tongji.ais.dto.DockRequest;
import com.tongji.ais.entity.BerthOccupancy;
import com.tongji.ais.entity.DockDetail;
import com.tongji.ais.entity.Vessel;
import com.tongji.ais.entity.VesselDock;
import com.tongji.ais.mapper.DockMapper;
import com.tongji.ais.mapper.PortMapper;
import com.tongji.ais.mapper.VesselMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class DockService {

    private final DockMapper dockMapper;
    private final VesselMapper vesselMapper;
    private final PortMapper portMapper;

    public List<DockDetail> list(Boolean active, Integer portId, int limit) {
        return dockMapper.findDocks(active, portId, Math.min(Math.max(limit, 1), 500));
    }

    public DockDetail get(Long dockId) {
        DockDetail d = dockMapper.findById(dockId);
        if (d == null) {
            throw new BizException(404, "停靠记录不存在: " + dockId);
        }
        return d;
    }

    /**
     * 登记靠泊。业务校验给出友好提示，最终的时段冲突与泊位状态由数据库触发器保证。
     */
    @Transactional
    public DockDetail dock(DockRequest req) {
        Vessel vessel = vesselMapper.findByMmsi(req.getMmsi());
        if (vessel == null) {
            throw new BizException(404, "船舶档案不存在，无法登记靠泊: " + req.getMmsi());
        }
        BerthOccupancy berth = portMapper.findBerth(req.getBerthId());
        if (berth == null) {
            throw new BizException(404, "泊位不存在: " + req.getBerthId());
        }
        if (berth.getMaxLength() != null && vessel.getLength() != null
                && vessel.getLength().compareTo(berth.getMaxLength()) > 0) {
            throw new BizException(409, "船长 " + vessel.getLength() + " 米超过泊位最大靠泊长度 "
                    + berth.getMaxLength() + " 米");
        }
        LocalDateTime arrival = req.getArrivalTime() == null ? LocalDateTime.now() : req.getArrivalTime();
        if (arrival.isAfter(LocalDateTime.now().plusMinutes(1))) {
            throw new BizException(400, "进港时间不能晚于当前时间");
        }
        if (dockMapper.countActiveByBerth(req.getBerthId()) > 0) {
            throw new BizException(409, "该泊位当前已有船舶停靠，请先登记离港");
        }
        if (dockMapper.countActiveByVessel(req.getMmsi()) > 0) {
            throw new BizException(409, "该船舶当前已停靠其他泊位，请先登记离港");
        }

        VesselDock d = new VesselDock();
        d.setMmsi(req.getMmsi());
        d.setBerthId(req.getBerthId());
        d.setArrivalTime(arrival);
        d.setDataSource("MANUAL");
        d.setNote(req.getNote());
        dockMapper.insert(d);
        return dockMapper.findById(d.getDockId());
    }

    @Transactional
    public DockDetail depart(Long dockId) {
        DockDetail d = get(dockId);
        if (d.getDepartureTime() != null) {
            throw new BizException(409, "该停靠记录已登记离港，无需重复操作");
        }
        LocalDateTime now = LocalDateTime.now();
        if (now.isBefore(d.getArrivalTime())) {
            throw new BizException(400, "离港时间不能早于进港时间");
        }
        dockMapper.depart(dockId, now);
        return dockMapper.findById(dockId);
    }

    public long activeCount() {
        return list(true, null, 500).size();
    }

    private boolean biggerThan(BigDecimal a, BigDecimal b) {
        return a != null && b != null && a.compareTo(b) > 0;
    }
}
