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

    /** MacAddress 到 ClientId 的映射 */
    private final Map<String, String> macToClientMap = new ConcurrentHashMap<>();

    /**
     * 注册客户端
     * 如果同一 macAddress 已存在旧连接，会先注销旧连接
     */
    public void registerClient(String clientId, String macAddress, WebSocketSession session) {
        // 如果同一 macAddress 已存在，先注销旧连接
        if (StrUtil.isNotEmpty(macAddress)) {
            String oldClientId = macToClientMap.get(macAddress.toLowerCase());
            if (oldClientId != null && !oldClientId.equals(clientId)) {
                ClientSession oldSession = clientSessions.remove(oldClientId);
                if (oldSession != null) {
                    log.info("检测到重复注册，注销旧连接: oldClientId={}, macAddress={}", oldClientId, macAddress);
                    try {
                        oldSession.getSession().close();
                    } catch (Exception e) {
                        log.warn("关闭旧连接异常: {}", e.getMessage());
                    }
                }
            }
        }

        ClientSession clientSession = new ClientSession(clientId, macAddress, session);
        clientSessions.put(clientId, clientSession);

        if (StrUtil.isNotEmpty(macAddress)) {
            macToClientMap.put(macAddress.toLowerCase(), clientId);
        }

        log.info("客户端注册成功: clientId={}, macAddress={}, 当前连接数={}",
                clientId, macAddress, clientSessions.size());
    }

    /**
     * 注销客户端
     */
    public void unregisterClient(String clientId) {
        ClientSession session = clientSessions.remove(clientId);
        if (session != null) {
            if (StrUtil.isNotEmpty(session.getMacAddress())) {
                macToClientMap.remove(session.getMacAddress().toLowerCase());
            }
            log.info("客户端断开连接: clientId={}, macAddress={}", clientId, session.getMacAddress());
        }
    }

    /**
     * 根据MAC地址获取会话
     */
    public ClientSession getSessionByMacAddress(String macAddress) {
        if (StrUtil.isEmpty(macAddress)) {
            return null;
        }
        String clientId = macToClientMap.get(macAddress.toLowerCase());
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
     * 检查MAC地址是否有在线客户端
     */
    public boolean isMacOnline(String macAddress) {
        if (StrUtil.isEmpty(macAddress)) {
            return false;
        }
        String clientId = macToClientMap.get(macAddress.toLowerCase());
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
