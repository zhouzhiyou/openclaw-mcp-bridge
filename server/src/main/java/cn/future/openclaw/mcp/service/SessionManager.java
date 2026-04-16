package cn.future.openclaw.mcp.service;

import cn.hutool.core.util.StrUtil;
import cn.hutool.http.HttpRequest;
import cn.hutool.http.HttpResponse;
import cn.hutool.json.JSONObject;
import cn.hutool.json.JSONUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

/**
 * 会话管理器
 * 通过调用本地管理服务 API 获取 AgentId 到 SessionId 的映射
 */
@Service
@Slf4j
public class SessionManager {

    /** 本地管理服务 API 地址 */
    @Value("${openclaw.local-api-url:http://127.0.0.1:48080}")
    private String localApiUrl;

    /** API 超时时间（毫秒） */
    @Value("${openclaw.local-api-timeout:5000}")
    private int apiTimeout;

    /**
     * 根据智能体 ID 获取会话 ID
     *
     * @param agentId 智能体 ID (X-Linx-Agent-Id)
     * @return 会话 ID，如果没有找到则返回 null
     */
    public String getSessionId(String agentId) {
        if (StrUtil.isEmpty(agentId)) {
            log.warn("agentId 为空，无法获取会话ID");
            return null;
        }

        try {
            // 调用本地管理服务 API
            String url = localApiUrl + "/localApi/openclaw/session?agentId=" + agentId;
            log.debug("调用本地服务获取会话: {}", url);

            HttpResponse response = HttpRequest.get(url)
                    .timeout(apiTimeout)
                    .execute();

            if (!response.isOk()) {
                log.error("调用本地服务失败: HTTP {}", response.getStatus());
                return null;
            }

            String body = response.body();
            JSONObject json = JSONUtil.parseObj(body);

            // 检查响应格式
            if (json.containsKey("data")) {
                JSONObject data = json.getJSONObject("data");
                if (data != null && data.getBool("success", false)) {
                    String sessionId = data.getStr("sessionId");
                    log.info("获取会话ID成功: agentId={} -> sessionId={}", agentId, sessionId);
                    return sessionId;
                } else {
                    String message = data != null ? data.getStr("message", "未知错误") : "无数据";
                    log.warn("获取会话ID失败: agentId={}, message={}", agentId, message);
                }
            }

            return null;

        } catch (Exception e) {
            log.error("调用本地服务异常: agentId={}, error={}", agentId, e.getMessage());
            return null;
        }
    }

    /**
     * 根据设备 MAC 地址获取会话 ID
     *
     * @param macAddress 设备 MAC 地址
     * @return 会话 ID，如果没有找到则返回 null
     */
    public String getSessionIdByMacAddress(String macAddress) {
        if (StrUtil.isEmpty(macAddress)) {
            return null;
        }

        try {
            String url = localApiUrl + "/localApi/openclaw/session/by-mac?macAddress=" + macAddress;
            log.debug("调用本地服务获取会话: {}", url);

            HttpResponse response = HttpRequest.get(url)
                    .timeout(apiTimeout)
                    .execute();

            if (!response.isOk()) {
                log.error("调用本地服务失败: HTTP {}", response.getStatus());
                return null;
            }

            String body = response.body();
            JSONObject json = JSONUtil.parseObj(body);

            if (json.containsKey("data")) {
                JSONObject data = json.getJSONObject("data");
                if (data != null && data.getBool("success", false)) {
                    return data.getStr("sessionId");
                }
            }

            return null;

        } catch (Exception e) {
            log.error("调用本地服务异常: macAddress={}, error={}", macAddress, e.getMessage());
            return null;
        }
    }

    /**
     * 检查是否有会话映射
     *
     * @param agentId 智能体 ID
     * @return 是否有映射
     */
    public boolean hasSession(String agentId) {
        return getSessionId(agentId) != null;
    }
}
