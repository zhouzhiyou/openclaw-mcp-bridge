package cn.future.openclaw.mcp.controller;

import cn.future.openclaw.mcp.controller.dto.*;
import cn.future.openclaw.mcp.service.LoginSessionService;
import cn.future.openclaw.mcp.service.WanwulianApiService;
import jakarta.validation.Valid;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 扫码登录控制器
 * 用于客户端扫码登录并选择设备
 */
@RestController
@RequestMapping("/api/login-session")
@Slf4j
public class LoginController {

    private final LoginSessionService loginSessionService;
    private final WanwulianApiService wanwulianApiService;

    public LoginController(LoginSessionService loginSessionService, WanwulianApiService wanwulianApiService) {
        this.loginSessionService = loginSessionService;
        this.wanwulianApiService = wanwulianApiService;
    }

    /**
     * 创建登录会话
     * 客户端调用此接口获取 sessionId，然后生成二维码
     */
    @PostMapping("/create")
    public ApiResult<Map<String, String>> createSession() {
        String sessionId = loginSessionService.createSession();
        return ApiResult.success(Map.of("sessionId", sessionId));
    }

    /**
     * 查询登录结果
     * 客户端轮询此接口，等待用户选择设备
     */
    @GetMapping("/result/{sessionId}")
    public ApiResult<Map<String, String>> getResult(@PathVariable String sessionId) {
        String macAddress = loginSessionService.getSessionResult(sessionId);
        if (macAddress != null) {
            return ApiResult.success(Map.of("macAddress", macAddress, "confirmed", "true"));
        } else {
            // 检查会话是否有效
            if (loginSessionService.isSessionValid(sessionId)) {
                return ApiResult.success(Map.of("confirmed", "false"));
            } else {
                return ApiResult.error("会话已过期，请重新扫码");
            }
        }
    }

    /**
     * 确认选择设备
     * 用户在页面上选择设备后调用此接口
     */
    @PostMapping("/confirm/{sessionId}")
    public ApiResult<Void> confirmDevice(
            @PathVariable String sessionId,
            @RequestBody Map<String, String> body) {

        String macAddress = body.get("macAddress");
        if (macAddress == null || macAddress.isEmpty()) {
            return ApiResult.error("请选择设备");
        }

        boolean success = loginSessionService.confirmSession(sessionId, macAddress);
        if (success) {
            return ApiResult.success("设备选择成功", null);
        } else {
            return ApiResult.error("会话无效或已过期");
        }
    }

    /**
     * 检查会话状态
     */
    @GetMapping("/status/{sessionId}")
    public ApiResult<Map<String, Object>> checkStatus(@PathVariable String sessionId) {
        boolean valid = loginSessionService.isSessionValid(sessionId);
        return ApiResult.success(Map.of("valid", valid));
    }

    /**
     * 发送验证码（用于扫码登录页面）
     */
    @PostMapping("/{sessionId}/captcha")
    public ApiResult<Void> sendCaptcha(
            @PathVariable String sessionId,
            @Valid @RequestBody SendCaptchaRequest request) {

        // 检查会话是否有效
        if (!loginSessionService.isSessionValid(sessionId)) {
            return ApiResult.error("二维码已过期，请重新扫码");
        }

        log.info("扫码登录 - 发送验证码: sessionId={}, phone={}", sessionId, request.getPhone());

        boolean success = wanwulianApiService.sendPhoneCaptcha(request.getPhone());
        if (success) {
            return ApiResult.success("验证码已发送", null);
        } else {
            return ApiResult.error("验证码发送失败，请稍后重试");
        }
    }

    /**
     * 手机号登录（用于扫码登录页面）
     */
    @PostMapping("/{sessionId}/login")
    public ApiResult<LoginResult> login(
            @PathVariable String sessionId,
            @Valid @RequestBody PhoneLoginRequest request) {

        // 检查会话是否有效
        if (!loginSessionService.isSessionValid(sessionId)) {
            return ApiResult.error("二维码已过期，请重新扫码");
        }

        log.info("扫码登录 - 登录请求: sessionId={}, phone={}", sessionId, request.getPhone());

        // 登录
        String token = wanwulianApiService.loginByPhone(request.getPhone(), request.getCaptcha());
        if (token == null) {
            return ApiResult.error("登录失败，请检查手机号和验证码");
        }

        // 获取设备列表
        List<Map<String, Object>> devices = wanwulianApiService.getDevices(token);

        // 转换为简化的设备信息
        List<LoginResult.DeviceInfo> deviceList = devices.stream()
                .map(device -> {
                    LoginResult.DeviceInfo info = new LoginResult.DeviceInfo();
                    info.setId((String) device.get("id"));
                    info.setMacAddress((String) device.get("macAddress"));
                    info.setAlias((String) device.get("alias"));
                    info.setBoard((String) device.get("board"));
                    Object lastConnected = device.get("lastConnectedAt");
                    info.setLastConnectedAt(lastConnected != null ? lastConnected.toString() : null);
                    return info;
                })
                .collect(Collectors.toList());

        LoginResult result = new LoginResult(token, deviceList);
        return ApiResult.success("登录成功", result);
    }
}
