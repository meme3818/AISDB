package com.tongji.ais.common;

import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.BadSqlGrammarException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

import java.sql.SQLException;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(BizException.class)
    public ResponseEntity<ApiResponse<Void>> handleBiz(BizException e) {
        HttpStatus status = HttpStatus.resolve(e.getCode());
        if (status == null) {
            status = HttpStatus.BAD_REQUEST;
        }
        return ResponseEntity.status(status)
                .body(ApiResponse.error(e.getCode(), e.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiResponse<Void>> handleValid(MethodArgumentNotValidException e) {
        String msg = e.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(f -> f.getField() + ": " + f.getDefaultMessage())
                .orElse("参数校验失败");
        return ResponseEntity.badRequest().body(ApiResponse.error(400, msg));
    }

    @ExceptionHandler({MissingServletRequestParameterException.class, MethodArgumentTypeMismatchException.class})
    public ResponseEntity<ApiResponse<Void>> handleParam(Exception e) {
        return ResponseEntity.badRequest().body(ApiResponse.error(400, "请求参数错误: " + e.getMessage()));
    }

    @ExceptionHandler(DuplicateKeyException.class)
    public ResponseEntity<ApiResponse<Void>> handleDuplicate(DuplicateKeyException e) {
        return ResponseEntity.status(HttpStatus.CONFLICT)
                .body(ApiResponse.error(409, "主键或唯一约束冲突，记录已存在"));
    }

    /**
     * 数据库完整性约束（外键 RESTRICT、CHECK、触发器 SIGNAL）统一转换为 409，
     * 前端可直接展示数据库返回的业务原因。
     */
    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ApiResponse<Void>> handleIntegrity(DataIntegrityViolationException e) {
        String raw = rootMessage(e);
        String msg = translateIntegrity(raw);
        log.warn("integrity violation: {}", raw);
        return ResponseEntity.status(HttpStatus.CONFLICT).body(ApiResponse.error(409, msg));
    }

    @ExceptionHandler(BadSqlGrammarException.class)
    public ResponseEntity<ApiResponse<Void>> handleSql(BadSqlGrammarException e) {
        log.error("sql error", e);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(ApiResponse.error(500, "SQL 执行失败: " + rootMessage(e)));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiResponse<Void>> handleOther(Exception e) {
        log.error("unhandled error", e);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(ApiResponse.error(500, "服务器内部错误: " + e.getMessage()));
    }

    private String rootMessage(Throwable e) {
        Throwable t = e;
        while (t.getCause() != null && t.getCause() != t) {
            t = t.getCause();
        }
        if (t instanceof SQLException se && se.getMessage() != null) {
            return se.getMessage();
        }
        return t.getMessage() == null ? e.getMessage() : t.getMessage();
    }

    private String translateIntegrity(String raw) {
        if (raw == null) {
            return "违反数据库完整性约束";
        }
        if (raw.contains("BERTH_CONFLICT")) {
            return "该泊位在所选时段已被占用（数据库触发器拒绝）";
        }
        if (raw.contains("VESSEL_CONFLICT")) {
            return "该船舶在所选时段已停靠其他泊位（数据库触发器拒绝）";
        }
        if (raw.contains("BERTH_TOO_SMALL")) {
            return "船长超过该泊位的最大靠泊长度（数据库触发器拒绝）";
        }
        if (raw.contains("INVALID_TIME")) {
            return "出港时间不能早于进港时间";
        }
        if (raw.contains("chk_dock_time")) {
            return "出港时间不能早于进港时间（CHECK 约束拒绝）";
        }
        if (raw.contains("chk_track_lat") || raw.contains("chk_track_lon")) {
            return "经纬度超出合法范围（CHECK 约束拒绝）";
        }
        if (raw.contains("chk_track_sog") || raw.contains("chk_track_cog") || raw.contains("chk_track_hdg")) {
            return "航速/航向数值超出合法范围（CHECK 约束拒绝）";
        }
        if (raw.contains("fk_track_vessel")) {
            return "该 MMSI 不存在于船舶档案，轨迹外键约束拒绝写入";
        }
        if (raw.contains("fk_dock_vessel")) {
            return "该 MMSI 不存在于船舶档案，无法登记靠泊";
        }
        if (raw.contains("fk_dock_berth")) {
            return "泊位不存在，无法登记靠泊";
        }
        if (raw.contains("Cannot delete or update a parent row")) {
            return "存在关联的轨迹或停靠记录，数据库外键限制删除";
        }
        if (raw.contains("Duplicate entry")) {
            return "主键或唯一键重复: " + raw.replace('\n', ' ');
        }
        return "数据库完整性约束拒绝: " + raw.replace('\n', ' ');
    }
}
