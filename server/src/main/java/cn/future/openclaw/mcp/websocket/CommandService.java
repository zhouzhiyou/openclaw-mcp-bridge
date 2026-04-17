package cn.future.openclaw.mcp.websocket;

import cn.hutool.core.util.IdUtil;
import cn.hutool.json.JSONObject;
import cn.hutool.json.JSONUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

/**
 * 命令执行服务
 */
@Service
@Slf4j
public class CommandService {

    @Value("${openclaw.command-timeout:120}")
    private int defaultTimeout;

    private final ClientSessionManager sessionManager;

    /** 等待响应的 Future 映射 */
    private final Map<String, CompletableFuture<String>> pendingRequests = new ConcurrentHashMap<>();

    public CommandService(ClientSessionManager sessionManager) {
        this.sessionManager = sessionManager;
    }

    /**
     * 发送命令到指定MAC地址的客户端
     */
    public CommandResult sendCommand(String macAddress, String command, Integer timeout) {
        // 获取客户端会话
        ClientSession clientSession = sessionManager.getSessionByMacAddress(macAddress);
        if (clientSession == null) {
            return CommandResult.error("设备 " + macAddress + " 的客户端未连接");
        }

        WebSocketSession session = clientSession.getSession();
        if (!session.isOpen()) {
            return CommandResult.error("设备 " + macAddress + " 的客户端连接已断开");
        }

        // 生成请求ID
        String requestId = IdUtil.fastSimpleUUID();
        int timeoutSeconds = timeout != null ? timeout : defaultTimeout;

        // 创建等待响应的 Future
        CompletableFuture<String> future = new CompletableFuture<>();
        pendingRequests.put(requestId, future);

        try {
            // 构建请求消息
            JSONObject request = new JSONObject();
            request.set("type", "command");
            request.set("requestId", requestId);
            request.set("command", command);
            request.set("timeout", timeoutSeconds);

            // 发送消息
            session.sendMessage(new TextMessage(request.toString()));
            log.info("发送命令到客户端: macAddress={}, requestId={}", macAddress, requestId);

            // 等待响应
            String result = future.get(timeoutSeconds + 10, TimeUnit.SECONDS);
            return CommandResult.success(result);

        } catch (TimeoutException e) {
            pendingRequests.remove(requestId);
            return CommandResult.error("命令执行超时");
        } catch (Exception e) {
            pendingRequests.remove(requestId);
            return CommandResult.error("执行异常: " + e.getMessage());
        }
    }

    /**
     * 处理客户端响应
     */
    public void handleResponse(String requestId, String result) {
        CompletableFuture<String> future = pendingRequests.remove(requestId);
        if (future != null) {
            future.complete(result);
            log.info("收到客户端响应: requestId={}", requestId);
        }
    }

    /**
     * 处理客户端错误响应
     */
    public void handleError(String requestId, String error) {
        CompletableFuture<String> future = pendingRequests.remove(requestId);
        if (future != null) {
            future.completeExceptionally(new RuntimeException(error));
            log.warn("客户端返回错误: requestId={}, error={}", requestId, error);
        }
    }
}
