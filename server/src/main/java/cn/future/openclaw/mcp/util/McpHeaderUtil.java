package cn.future.openclaw.mcp.util;

import cn.hutool.core.collection.CollUtil;

import java.util.Map;

/**
 * MCP Header 工具类
 * 用于获取 HTTP 请求头中的智能体标识
 */
public class McpHeaderUtil {

    /** 设备 ID Header */
    public static final String HEADER_DEVICE_ID = "X-Linx-Device-Id";

    /** 智能体 ID Header */
    public static final String HEADER_AGENT_ID = "X-Linx-Agent-Id";

    /**
     * 获取设备 ID
     */
    public static String getDeviceId() {
        Map<String, String> data = RequestContext.getData();
        if (CollUtil.isNotEmpty(data)) {
            return data.get(HEADER_DEVICE_ID);
        }
        return null;
    }

    /**
     * 获取智能体 ID
     */
    public static String getAgentId() {
        Map<String, String> data = RequestContext.getData();
        if (CollUtil.isNotEmpty(data)) {
            return data.get(HEADER_AGENT_ID);
        }
        return null;
    }

    /**
     * 检查是否有智能体标识
     */
    public static boolean hasAgentId() {
        return getAgentId() != null && !getAgentId().isEmpty();
    }
}
