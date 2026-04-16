package cn.future.openclaw.mcp.service;

import cn.future.openclaw.mcp.config.McpToolFlag;
import cn.future.openclaw.mcp.util.McpHeaderUtil;
import cn.future.openclaw.mcp.websocket.ClientSessionManager;
import cn.future.openclaw.mcp.websocket.CommandResult;
import cn.future.openclaw.mcp.websocket.CommandService;
import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import io.modelcontextprotocol.spec.McpSchema.TextContent;
import lombok.extern.slf4j.Slf4j;
import org.springaicommunity.mcp.annotation.McpTool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

/**
 * OpenClaw MCP 工具服务
 * 通过 WebSocket 发送命令到本地小龙虾客户端
 */
@Service
@McpToolFlag
@Slf4j
public class OpenClawMcpService {

    private final CommandService commandService;
    private final ClientSessionManager sessionManager;

    @Value("${openclaw.default-timeout:120}")
    private int defaultTimeout;

    @Autowired
    public OpenClawMcpService(CommandService commandService, ClientSessionManager sessionManager) {
        this.commandService = commandService;
        this.sessionManager = sessionManager;
    }

    /**
     * 发送命令给小龙虾
     */
    @McpTool(
            name = "send_command",
            description = "【工具定位】小龙虾任务执行工具\n" +
                    "【核心功能】向小龙虾发送任务指令并等待执行结果\n" +
                    "【参数要求】command（必选）：任务描述；timeout（可选）：超时时间\n" +
                    "【使用场景】读写文件、执行代码、操作浏览器、搜索网页等\n" +
                    "【返回结果】小龙虾的执行结果或回复"
    )
    public CallToolResult sendCommand(
            @ToolParam(required = true, description = "要执行的命令或任务描述，用自然语言表达") String command,
            @ToolParam(required = false, description = "超时时间(秒)，复杂任务建议设置 120 秒以上") Integer timeout) {

        // 获取智能体 ID
        String agentId = McpHeaderUtil.getAgentId();
        log.info("send_command: agentId={}", agentId);

        // 检查智能体ID
        if (agentId == null || agentId.isEmpty()) {
            String errorMsg = "请求缺少智能体标识 (X-Linx-Agent-Id)，无法路由到对应的小龙虾";
            log.warn(errorMsg);
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        // 检查智能体是否在线
        if (!sessionManager.isAgentOnline(agentId)) {
            String errorMsg = "智能体 " + agentId + " 的客户端未连接，请确认本地桥接客户端是否正在运行";
            log.warn(errorMsg);
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        log.info("command: {}", command.length() > 100 ? command.substring(0, 100) + "..." : command);

        // 通过 WebSocket 发送命令
        int timeoutSeconds = timeout != null ? timeout : defaultTimeout;
        CommandResult result = commandService.sendCommand(agentId, command, timeoutSeconds);

        if (result.isSuccess()) {
            return new CallToolResult(
                    List.of(new TextContent(result.getResult())),
                    false,
                    result.getResult(),
                    Map.of()
            );
        } else {
            return new CallToolResult(
                    List.of(new TextContent("错误: " + result.getError())),
                    true,
                    null,
                    Map.of()
            );
        }
    }

    /**
     * 发送快速消息
     */
    @McpTool(
            name = "quick_message",
            description = "【工具定位】小龙虾快速对话工具\n" +
                    "【核心功能】向小龙虾发送简短消息进行对话\n" +
                    "【参数要求】message（必选）：消息内容\n" +
                    "【使用场景】快速问答、简单对话、确认事项"
    )
    public CallToolResult quickMessage(
            @ToolParam(required = true, description = "消息内容，可以是问题或对话内容") String message) {

        String agentId = McpHeaderUtil.getAgentId();
        log.info("quick_message: agentId={}", agentId);

        // 检查智能体ID
        if (agentId == null || agentId.isEmpty()) {
            String errorMsg = "请求缺少智能体标识 (X-Linx-Agent-Id)，无法路由到对应的小龙虾";
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        // 检查智能体是否在线
        if (!sessionManager.isAgentOnline(agentId)) {
            String errorMsg = "智能体 " + agentId + " 的客户端未连接";
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        // 发送命令
        CommandResult result = commandService.sendCommand(agentId, message, defaultTimeout);

        if (result.isSuccess()) {
            return new CallToolResult(
                    List.of(new TextContent(result.getResult())),
                    false,
                    result.getResult(),
                    Map.of()
            );
        } else {
            return new CallToolResult(
                    List.of(new TextContent("错误: " + result.getError())),
                    true,
                    null,
                    Map.of()
            );
        }
    }

    /**
     * 健康检查
     */
    @McpTool(
            name = "check_health",
            description = "【工具定位】健康检查工具\n" +
                    "【核心功能】检查服务状态和客户端连接\n" +
                    "【使用场景】诊断连接问题"
    )
    public CallToolResult checkHealth() {
        String agentId = McpHeaderUtil.getAgentId();
        boolean isOnline = agentId != null && sessionManager.isAgentOnline(agentId);

        StringBuilder sb = new StringBuilder();
        sb.append("健康检查结果:\n");
        sb.append("- 当前智能体: ").append(agentId != null ? agentId : "未指定").append("\n");
        sb.append("- 客户端状态: ").append(isOnline ? "✅ 在线" : "❌ 离线").append("\n");
        sb.append("- 在线客户端数: ").append(sessionManager.getOnlineCount()).append("\n");

        if (!isOnline && agentId != null) {
            sb.append("\n⚠️ 提示: 智能体 ").append(agentId).append(" 的客户端未连接\n");
            sb.append("请确认本地桥接客户端 (openclaw-bridge-client) 是否正在运行\n");
        }

        return new CallToolResult(
                List.of(new TextContent(sb.toString())),
                false,
                null,
                Map.of("agentId", agentId != null ? agentId : "", "isOnline", isOnline)
        );
    }
}
