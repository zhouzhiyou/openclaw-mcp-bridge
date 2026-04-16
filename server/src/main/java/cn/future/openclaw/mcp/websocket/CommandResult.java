package cn.future.openclaw.mcp.websocket;

import lombok.Data;

/**
 * 命令执行结果
 */
@Data
public class CommandResult {

    /** 是否成功 */
    private boolean success;

    /** 结果内容 */
    private String result;

    /** 错误信息 */
    private String error;

    public static CommandResult success(String result) {
        CommandResult r = new CommandResult();
        r.setSuccess(true);
        r.setResult(result);
        return r;
    }

    public static CommandResult error(String error) {
        CommandResult r = new CommandResult();
        r.setSuccess(false);
        r.setError(error);
        return r;
    }
}
