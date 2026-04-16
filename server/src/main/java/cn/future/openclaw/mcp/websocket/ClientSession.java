package cn.future.openclaw.mcp.websocket;

import lombok.Data;
import org.springframework.web.socket.WebSocketSession;

import java.time.LocalDateTime;

/**
 * 客户端会话信息
 */
@Data
public class ClientSession {

    /** 客户端ID */
    private String clientId;

    /** 智能体ID */
    private String agentId;

    /** WebSocket 会话 */
    private WebSocketSession session;

    /** 连接时间 */
    private LocalDateTime connectTime;

    /** 最后活跃时间 */
    private LocalDateTime lastActiveTime;

    public ClientSession(String clientId, String agentId, WebSocketSession session) {
        this.clientId = clientId;
        this.agentId = agentId;
        this.session = session;
        this.connectTime = LocalDateTime.now();
        this.lastActiveTime = LocalDateTime.now();
    }

    public void touch() {
        this.lastActiveTime = LocalDateTime.now();
    }
}
