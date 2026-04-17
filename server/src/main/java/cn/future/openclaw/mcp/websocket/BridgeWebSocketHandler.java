package cn.future.openclaw.mcp.websocket;

import cn.hutool.json.JSONObject;
import cn.hutool.json.JSONUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.*;

import java.io.IOException;

/**
 * WebSocket 处理器
 * 处理本地桥接客户端的连接和消息
 */
@Component
@Slf4j
public class BridgeWebSocketHandler implements WebSocketHandler {

    @Autowired
    private ClientSessionManager sessionManager;

    @Autowired
    private CommandService commandService;

    @Override
    public void afterConnectionEstablished(WebSocketSession session) throws Exception {
        log.info("新的WebSocket连接: sessionId={}, remoteAddress={}",
                session.getId(), session.getRemoteAddress());
    }

    @Override
    public void handleMessage(WebSocketSession session, WebSocketMessage<?> message) throws Exception {
        if (message instanceof TextMessage) {
            String payload = ((TextMessage) message).getPayload();
            log.debug("收到消息: sessionId={}, payload={}", session.getId(),
                    payload.length() > 200 ? payload.substring(0, 200) + "..." : payload);

            try {
                JSONObject json = JSONUtil.parseObj(payload);
                String type = json.getStr("type");

                switch (type) {
                    case "register":
                        handleRegister(session, json);
                        break;
                    case "response":
                        handleResponse(json);
                        break;
                    case "error":
                        handleError(json);
                        break;
                    case "heartbeat":
                        handleHeartbeat(session, json);
                        break;
                    default:
                        log.warn("未知消息类型: type={}", type);
                }
            } catch (Exception e) {
                log.error("处理消息异常: {}", e.getMessage());
                sendError(session, "处理消息异常: " + e.getMessage());
            }
        }
    }

    @Override
    public void handleTransportError(WebSocketSession session, Throwable exception) throws Exception {
        log.error("WebSocket传输错误: sessionId={}, error={}", session.getId(), exception.getMessage());
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) throws Exception {
        log.info("WebSocket连接关闭: sessionId={}, status={}", session.getId(), status);
        String clientId = (String) session.getAttributes().get("clientId");
        if (clientId != null) {
            sessionManager.unregisterClient(clientId);
        }
    }

    @Override
    public boolean supportsPartialMessages() {
        return false;
    }

    /**
     * 处理客户端注册
     */
    private void handleRegister(WebSocketSession session, JSONObject json) throws IOException {
        String clientId = json.getStr("clientId");
        String macAddress = json.getStr("macAddress");

        if (clientId == null || clientId.isEmpty()) {
            sendError(session, "注册失败: clientId 不能为空");
            return;
        }

        if (macAddress == null || macAddress.isEmpty()) {
            sendError(session, "注册失败: macAddress 不能为空");
            return;
        }

        // 注册客户端
        sessionManager.registerClient(clientId, macAddress, session);
        session.getAttributes().put("clientId", clientId);

        // 发送注册成功响应
        JSONObject response = new JSONObject();
        response.set("type", "register_ack");
        response.set("success", true);
        response.set("clientId", clientId);
        response.set("macAddress", macAddress);
        session.sendMessage(new TextMessage(response.toString()));

        log.info("客户端注册成功: clientId={}, macAddress={}", clientId, macAddress);
    }

    /**
     * 处理命令响应
     */
    private void handleResponse(JSONObject json) {
        String requestId = json.getStr("requestId");
        String result = json.getStr("result");
        if (requestId != null) {
            commandService.handleResponse(requestId, result);
        }
    }

    /**
     * 处理错误响应
     */
    private void handleError(JSONObject json) {
        String requestId = json.getStr("requestId");
        String error = json.getStr("error");
        if (requestId != null) {
            commandService.handleError(requestId, error);
        }
    }

    /**
     * 处理心跳
     */
    private void handleHeartbeat(WebSocketSession session, JSONObject json) throws IOException {
        String clientId = json.getStr("clientId");
        if (clientId != null) {
            sessionManager.touchClient(clientId);
        }

        JSONObject response = new JSONObject();
        response.set("type", "heartbeat_ack");
        session.sendMessage(new TextMessage(response.toString()));
    }

    private void sendError(WebSocketSession session, String error) throws IOException {
        JSONObject response = new JSONObject();
        response.set("type", "error");
        response.set("message", error);
        session.sendMessage(new TextMessage(response.toString()));
    }
}
