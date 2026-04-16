package cn.future.openclaw.mcp.websocket;

import cn.hutool.core.util.StrUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.web.socket.WebSocketSession;

import java.util.Collection;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 客户端会话管理器
 */
@Service
@Slf4j
public class ClientSessionManager {

    /** 客户端会话映射: clientId -> ClientSession */
    private final Map<String, ClientSession> clientSessions = new ConcurrentHashMap<>();

    /** AgentId 到 ClientId 的映射 */
    private final Map<String, String> agentToClientMap = new ConcurrentHashMap<>();

    /**
     * 注册客户端
     */
    public void registerClient(String clientId, String agentId, WebSocketSession session) {
        ClientSession clientSession = new ClientSession(clientId, agentId, session);
        clientSessions.put(clientId, clientSession);

        if (StrUtil.isNotEmpty(agentId)) {
            agentToClientMap.put(agentId, clientId);
        }

        log.info("客户端注册成功: clientId={}, agentId={}, 当前连接数={}",
                clientId, agentId, clientSessions.size());
    }

    /**
     * 注销客户端
     */
    public void unregisterClient(String clientId) {
        ClientSession session = clientSessions.remove(clientId);
        if (session != null) {
            if (StrUtil.isNotEmpty(session.getAgentId())) {
                agentToClientMap.remove(session.getAgentId());
            }
            log.info("客户端断开连接: clientId={}, agentId={}", clientId, session.getAgentId());
        }
    }

    /**
     * 根据智能体ID获取会话
     */
    public ClientSession getSessionByAgentId(String agentId) {
        String clientId = agentToClientMap.get(agentId);
        if (clientId != null) {
            return clientSessions.get(clientId);
        }
        return null;
    }

    /**
     * 根据客户端ID获取会话
     */
    public ClientSession getSessionByClientId(String clientId) {
        return clientSessions.get(clientId);
    }

    /**
     * 检查智能体是否有在线客户端
     */
    public boolean isAgentOnline(String agentId) {
        String clientId = agentToClientMap.get(agentId);
        if (clientId != null) {
            ClientSession session = clientSessions.get(clientId);
            return session != null && session.getSession().isOpen();
        }
        return false;
    }

    /**
     * 获取在线客户端数量
     */
    public int getOnlineCount() {
        return clientSessions.size();
    }

    /**
     * 获取所有会话
     */
    public Collection<ClientSession> getAllSessions() {
        return clientSessions.values();
    }

    /**
     * 更新客户端活跃时间
     */
    public void touchClient(String clientId) {
        ClientSession session = clientSessions.get(clientId);
        if (session != null) {
            session.touch();
        }
    }
}
