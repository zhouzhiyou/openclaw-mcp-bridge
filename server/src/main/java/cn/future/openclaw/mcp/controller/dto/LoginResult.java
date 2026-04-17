package cn.future.openclaw.mcp.controller.dto;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

/**
 * 登录结果
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class LoginResult {

    /** 登录 Token */
    private String token;

    /** 设备列表 */
    private List<DeviceInfo> devices;

    /**
     * 设备信息
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    public static class DeviceInfo {
        /** 设备ID */
        private String id;

        /** MAC 地址 */
        private String macAddress;

        /** 设备别名 */
        private String alias;

        /** 设备型号 */
        private String board;

        /** 最后连接时间 */
        private String lastConnectedAt;
    }
}
