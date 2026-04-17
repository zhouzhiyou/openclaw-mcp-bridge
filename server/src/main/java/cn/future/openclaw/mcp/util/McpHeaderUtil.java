package cn.future.openclaw.mcp.util;

import cn.hutool.core.collection.CollUtil;

import java.util.Map;

/**
 * MCP Header 工具类
 * 用于获取 HTTP 请求头中的设备标识
 */
public class McpHeaderUtil {

    /** 设备 ID Header */
    public static final String HEADER_DEVICE_ID = "X-Linx-Device-Id";

    /** 智能体 ID Header */
    public static final String HEADER_AGENT_ID = "X-Linx-Agent-Id";

    /** MAC 地址 Header */
    public static final String HEADER_MAC_ADDRESS = "X-Linx-Device-Id";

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
     * 获取 MAC 地址
     */
    public static String getMacAddress() {
        Map<String, String> data = RequestContext.getData();
        if (CollUtil.isNotEmpty(data)) {
            return data.get(HEADER_MAC_ADDRESS);
        }
        return null;
    }

    /**
     * 检查是否有 MAC 地址
     */
    public static boolean hasMacAddress() {
        return getMacAddress() != null && !getMacAddress().isEmpty();
    }
}
