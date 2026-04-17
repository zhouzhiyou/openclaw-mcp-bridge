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
            description = "向小龙虾发送任务指令并等待执行结果。\n" +
                    "\n" +
                    "小龙虾是一个运行在用户本地的 AI Agent，具备以下能力：\n" +
                    "- 读写文件、执行代码、操作浏览器\n" +
                    "- 搜索网页、访问飞书文档\n" +
                    "- 控制电脑上的应用程序\n" +
                    "- 回答问题和提供建议\n" +
                    "\n" +
                    "【使用场景】\n" +
                    "当你需要帮用户完成实际操作时使用此工具，例如：\n" +
                    "- \"帮我在 D:\\\\projects 目录创建一个 README.md 文件\"\n" +
                    "- \"打开浏览器搜索今天的新闻\"\n" +
                    "- \"读取 C:\\\\config.yaml 的内容并分析\"\n" +
                    "\n" +
                    "【返回结果】\n" +
                    "返回小龙虾的执行结果或回复，可能是：\n" +
                    "- 任务完成确认\n" +
                    "- 文件内容或操作结果\n" +
                    "- 问题解答或建议\n" +
                    "- 错误信息（如任务无法完成）\n" +
                    "\n" +
                    "【注意事项】\n" +
                    "- 用自然语言描述任务即可，小龙虾会理解并执行\n" +
                    "- 复杂任务可能需要较长时间，可适当增加 timeout\n" +
                    "- 执行结果应直接传达给用户，无需过度转述"
    )
    public CallToolResult sendCommand(
            @ToolParam(required = true, description = "要执行的命令或任务描述，用自然语言表达") String command,
            @ToolParam(required = false, description = "超时时间(秒)，复杂任务建议设置 120 秒以上") Integer timeout) {

        // 获取设备 MAC 地址
        String macAddress = McpHeaderUtil.getMacAddress();
        log.info("send_command: macAddress={}", macAddress);

        // 检查 MAC 地址
        if (macAddress == null || macAddress.isEmpty()) {
            String errorMsg = "请求缺少设备标识 (X-Linx-Mac-Address)，无法路由到对应的小龙虾";
            log.warn(errorMsg);
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        // 检查设备是否在线
        if (!sessionManager.isMacOnline(macAddress)) {
            String errorMsg = "设备 " + macAddress + " 的客户端未连接，请确认本地桥接客户端是否正在运行";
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
        CommandResult result = commandService.sendCommand(macAddress, command, timeoutSeconds);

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
            description = "向小龙虾发送简短消息进行对话。\n" +
                    "\n" +
                    "适用于快速问答或简单交互，小龙虾会以对话方式回复。\n" +
                    "\n" +
                    "【使用场景】\n" +
                    "- 快速询问问题\n" +
                    "- 简单的日常对话\n" +
                    "- 确认或提醒事项\n" +
                    "\n" +
                    "【返回结果】\n" +
                    "返回小龙虾的文本回复，通常是对话形式的内容。\n" +
                    "\n" +
                    "【注意事项】\n" +
                    "- 此工具超时时间固定，复杂任务请使用 send_command\n" +
                    "- 回复内容直接展示给用户即可"
    )
    public CallToolResult quickMessage(
            @ToolParam(required = true, description = "消息内容，可以是问题或对话内容") String message) {

        String macAddress = McpHeaderUtil.getMacAddress();
        log.info("quick_message: macAddress={}", macAddress);

        // 检查 MAC 地址
        if (macAddress == null || macAddress.isEmpty()) {
            String errorMsg = "请求缺少设备标识 (X-Linx-Mac-Address)，无法路由到对应的小龙虾";
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        // 检查设备是否在线
        if (!sessionManager.isMacOnline(macAddress)) {
            String errorMsg = "设备 " + macAddress + " 的客户端未连接";
            return new CallToolResult(
                    List.of(new TextContent("错误: " + errorMsg)),
                    true,
                    null,
                    Map.of()
            );
        }

        // 发送命令
        CommandResult result = commandService.sendCommand(macAddress, message, defaultTimeout);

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
        String macAddress = McpHeaderUtil.getMacAddress();
        boolean isOnline = macAddress != null && sessionManager.isMacOnline(macAddress);

        StringBuilder sb = new StringBuilder();
        sb.append("健康检查结果:\n");
        sb.append("- 当前设备: ").append(macAddress != null ? macAddress : "未指定").append("\n");
        sb.append("- 客户端状态: ").append(isOnline ? "✅ 在线" : "❌ 离线").append("\n");
        sb.append("- 在线客户端数: ").append(sessionManager.getOnlineCount()).append("\n");

        if (!isOnline && macAddress != null) {
            sb.append("\n⚠️ 提示: 设备 ").append(macAddress).append(" 的客户端未连接\n");
            sb.append("请确认本地桥接客户端是否正在运行\n");
        }

        return new CallToolResult(
                List.of(new TextContent(sb.toString())),
                false,
                null,
                Map.of("macAddress", macAddress != null ? macAddress : "", "isOnline", isOnline)
        );
    }
}
