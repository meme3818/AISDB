package com.tongji.ais.service;

import com.tongji.ais.common.BizException;
import com.tongji.ais.common.PageResult;
import com.tongji.ais.dto.VesselForm;
import com.tongji.ais.entity.Vessel;
import com.tongji.ais.mapper.VesselMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.util.List;

@Service
@RequiredArgsConstructor
public class VesselService {

    private final VesselMapper vesselMapper;

    public PageResult<Vessel> page(int page, int size, String mmsi, String shipType, String keyword) {
        int p = Math.max(page, 1);
        int s = Math.min(Math.max(size, 1), 200);
        long total = vesselMapper.count(trim(mmsi), trim(shipType), trim(keyword));
        List<Vessel> list = vesselMapper.findPage(trim(mmsi), trim(shipType), trim(keyword), (p - 1) * s, s);
        return new PageResult<>(total, p, s, list);
    }

    public Vessel get(String mmsi) {
        Vessel v = vesselMapper.findByMmsi(mmsi);
        if (v == null) {
            throw new BizException(404, "未找到 MMSI=" + mmsi + " 的船舶档案");
        }
        return v;
    }

    @Transactional
    public Vessel create(VesselForm form) {
        if (vesselMapper.findByMmsi(form.getMmsi()) != null) {
            throw new BizException(409, "MMSI " + form.getMmsi() + " 已存在，不能重复创建");
        }
        Vessel v = toEntity(form);
        v.setDataSource("MANUAL");
        v.setQuality("PROVISIONAL");
        if (!StringUtils.hasText(v.getRemark())) {
            v.setRemark("人工录入");
        }
        try {
            vesselMapper.insert(v);
        } catch (DuplicateKeyException e) {
            throw new BizException(409, "MMSI " + form.getMmsi() + " 已存在（数据库主键约束拒绝）");
        }
        return vesselMapper.findByMmsi(form.getMmsi());
    }

    @Transactional
    public Vessel update(String mmsi, VesselForm form) {
        Vessel existing = get(mmsi);
        if (!mmsi.equals(form.getMmsi())) {
            throw new BizException(400, "MMSI 不允许修改");
        }
        Vessel v = toEntity(form);
        v.setDataSource(existing.getDataSource());
        v.setQuality(StringUtils.hasText(v.getQuality()) ? v.getQuality() : existing.getQuality());
        v.setRemark(StringUtils.hasText(v.getRemark()) ? v.getRemark() : existing.getRemark());
        vesselMapper.update(v);
        return vesselMapper.findByMmsi(mmsi);
    }

    @Transactional
    public void delete(String mmsi) {
        Vessel v = get(mmsi);
        if (v.getTrackCount() != null && v.getTrackCount() > 0) {
            throw new BizException(409, "该船舶存在 " + v.getTrackCount() + " 个轨迹点，禁止删除（外键限制）");
        }
        if (v.getDockCount() != null && v.getDockCount() > 0) {
            throw new BizException(409, "该船舶存在 " + v.getDockCount() + " 条停靠记录，禁止删除（外键限制）");
        }
        vesselMapper.delete(mmsi);
    }

    public List<String> shipTypes() {
        return vesselMapper.listShipTypes();
    }

    private Vessel toEntity(VesselForm form) {
        Vessel v = new Vessel();
        v.setMmsi(form.getMmsi());
        v.setShipName(blankToNull(form.getShipName()));
        v.setImo(blankToNull(form.getImo()));
        v.setCallSign(blankToNull(form.getCallSign()));
        v.setShipType(blankToNull(form.getShipType()));
        v.setLength(form.getLength());
        v.setWidth(form.getWidth());
        v.setDraft(form.getDraft());
        return v;
    }

    private String trim(String s) {
        return s == null ? null : s.trim();
    }

    private String blankToNull(String s) {
        return StringUtils.hasText(s) ? s.trim() : null;
    }
}
