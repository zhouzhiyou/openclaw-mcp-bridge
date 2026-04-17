package cn.future.openclaw.mcp.config;

import cn.hutool.core.util.StrUtil;
import cn.future.openclaw.mcp.util.McpHeaderUtil;
import cn.future.openclaw.mcp.util.RequestContext;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.HandlerInterceptor;

import java.util.HashMap;
import java.util.Map;

/**
 * HTTP 请求头拦截器
 * 提取 X-Linx-Mac-Address 等标识存入请求上下文
 */
@Component
public class HttpHeaderInterceptor implements HandlerInterceptor {

    private static final Logger logger = LoggerFactory.getLogger(HttpHeaderInterceptor.class);

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        // 提取请求头
        String deviceId = request.getHeader(McpHeaderUtil.HEADER_DEVICE_ID);
        String agentId = request.getHeader(McpHeaderUtil.HEADER_AGENT_ID);
        String macAddress = request.getHeader(McpHeaderUtil.HEADER_MAC_ADDRESS);

        Map<String, String> headerData = new HashMap<>();

        if (StrUtil.isNotEmpty(deviceId)) {
            headerData.put(McpHeaderUtil.HEADER_DEVICE_ID, deviceId);
        }

        if (StrUtil.isNotEmpty(agentId)) {
            headerData.put(McpHeaderUtil.HEADER_AGENT_ID, agentId);
        }

        if (StrUtil.isNotEmpty(macAddress)) {
            headerData.put(McpHeaderUtil.HEADER_MAC_ADDRESS, macAddress);
            logger.debug("请求来自设备: {}", macAddress);
        }

        // 存入上下文
        RequestContext.setData(headerData);

        return true;
    }

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response,
                                Object handler, Exception ex) {
        // 清理上下文，避免内存泄漏
        RequestContext.clear();
    }
}
