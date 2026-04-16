package cn.future.openclaw.mcp;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * OpenClaw MCP Server - 多智能体统一 MCP 服务
 *
 * 让多个智能体通过同一个 MCP 服务控制对应的小龙虾
 */
@SpringBootApplication
public class OpenClawMcpApplication {

    public static void main(String[] args) {
        SpringApplication.run(OpenClawMcpApplication.class, args);
    }
}
