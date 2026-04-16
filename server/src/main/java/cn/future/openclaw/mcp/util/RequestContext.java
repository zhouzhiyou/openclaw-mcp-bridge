package cn.future.openclaw.mcp.util;

import java.util.Map;

/**
 * 请求上下文工具类，使用 ThreadLocal 存储当前请求的信息
 * 以便在服务层中访问 HTTP 请求头中的智能体标识
 */
public class RequestContext {

    private static final ThreadLocal<Map<String, String>> REQUEST_HOLDER = new ThreadLocal<>();

    /**
     * 设置当前请求的数据
     */
    public static void setData(Map<String, String> data) {
        REQUEST_HOLDER.set(data);
    }

    /**
     * 获取当前请求的数据
     */
    public static Map<String, String> getData() {
        return REQUEST_HOLDER.get();
    }

    /**
     * 清除当前请求的数据（请求处理完成后调用）
     */
    public static void clear() {
        REQUEST_HOLDER.remove();
    }

    /**
     * 获取指定 Header 的值
     */
    public static String getHeader(String key) {
        Map<String, String> data = getData();
        return data != null ? data.get(key) : null;
    }
}
