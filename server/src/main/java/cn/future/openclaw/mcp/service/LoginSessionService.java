package cn.future.openclaw.mcp.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 登录会话服务
 * 管理扫码登录的会话状态
 */
@Service
@Slf4j
public class LoginSessionService {

    /**
     * 会话信息
     */
    private static class SessionInfo {
        String macAddress;
        LocalDateTime createTime;
        LocalDateTime expireTime;
        boolean confirmed;
    }

    /** 会话存储: sessionId -> SessionInfo */
    private final Map<String, SessionInfo> sessions = new ConcurrentHashMap<>();

    /** 会话有效期（分钟） */
    private static final int SESSION_EXPIRE_MINUTES = 5;

    /**
     * 创建会话
     * @return sessionId
     */
    public String createSession() {
        String sessionId = java.util.UUID.randomUUID().toString().replace("-", "").substring(0, 16);

        SessionInfo info = new SessionInfo();
        info.createTime = LocalDateTime.now();
        info.expireTime = info.createTime.plusMinutes(SESSION_EXPIRE_MINUTES);
        info.confirmed = false;

        sessions.put(sessionId, info);
        log.info("创建登录会话: sessionId={}", sessionId);

        return sessionId;
    }

    /**
     * 确认会话（用户选择了设备）
     */
    public boolean confirmSession(String sessionId, String macAddress) {
        SessionInfo info = sessions.get(sessionId);
        if (info == null) {
            log.warn("会话不存在: sessionId={}", sessionId);
            return false;
        }

        if (LocalDateTime.now().isAfter(info.expireTime)) {
            log.warn("会话已过期: sessionId={}", sessionId);
            sessions.remove(sessionId);
            return false;
        }

        info.macAddress = macAddress;
        info.confirmed = true;
        log.info("会话已确认: sessionId={}, macAddress={}", sessionId, macAddress);

        return true;
    }

    /**
     * 查询会话结果
     * @return MAC 地址，如果未确认返回 null
     */
    public String getSessionResult(String sessionId) {
        SessionInfo info = sessions.get(sessionId);
        if (info == null) {
            return null;
        }

        if (LocalDateTime.now().isAfter(info.expireTime)) {
            sessions.remove(sessionId);
            return null;
        }

        if (info.confirmed) {
            String macAddress = info.macAddress;
            // 返回后删除会话
            sessions.remove(sessionId);
            return macAddress;
        }

        return null;
    }

    /**
     * 检查会话是否存在且有效
     */
    public boolean isSessionValid(String sessionId) {
        SessionInfo info = sessions.get(sessionId);
        if (info == null) {
            return false;
        }
        return !LocalDateTime.now().isAfter(info.expireTime);
    }

    /**
     * 定时清理过期会话
     */
    @Scheduled(fixedRate = 60000) // 每分钟执行一次
    public void cleanExpiredSessions() {
        LocalDateTime now = LocalDateTime.now();
        int count = 0;

        for (Map.Entry<String, SessionInfo> entry : sessions.entrySet()) {
            if (now.isAfter(entry.getValue().expireTime)) {
                sessions.remove(entry.getKey());
                count++;
            }
        }

        if (count > 0) {
            log.info("清理过期会话: count={}", count);
        }
    }
}
