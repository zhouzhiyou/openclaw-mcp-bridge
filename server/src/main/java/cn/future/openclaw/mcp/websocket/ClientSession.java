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

    /** 设备MAC地址 */
    private String macAddress;

    /** WebSocket 会话 */
    private WebSocketSession session;

    /** 连接时间 */
    private LocalDateTime connectTime;

    /** 最后活跃时间 */
    private LocalDateTime lastActiveTime;

    public ClientSession(String clientId, String macAddress, WebSocketSession session) {
        this.clientId = clientId;
        this.macAddress = macAddress;
        this.session = session;
        this.connectTime = LocalDateTime.now();
        this.lastActiveTime = LocalDateTime.now();
    }

    public void touch() {
        this.lastActiveTime = LocalDateTime.now();
    }
}
