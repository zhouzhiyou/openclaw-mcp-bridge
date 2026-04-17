package cn.future.openclaw.mcp.controller;

import cn.future.openclaw.mcp.controller.dto.*;
import cn.future.openclaw.mcp.service.WanwulianApiService;
import jakarta.validation.Valid;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 用户登录控制器
 * 用于客户端扫码登录并获取设备列表
 */
@RestController
@RequestMapping("/api/user")
@Slf4j
public class UserLoginController {

    private final WanwulianApiService wanwulianApiService;

    public UserLoginController(WanwulianApiService wanwulianApiService) {
        this.wanwulianApiService = wanwulianApiService;
    }

    /**
     * 发送手机验证码
     */
    @PostMapping("/captcha")
    public ApiResult<Void> sendCaptcha(@Valid @RequestBody SendCaptchaRequest request) {
        log.info("发送验证码请求: phone={}", request.getPhone());

        boolean success = wanwulianApiService.sendPhoneCaptcha(request.getPhone());
        if (success) {
            return ApiResult.success("验证码已发送", null);
        } else {
            return ApiResult.error("验证码发送失败，请稍后重试");
        }
    }

    /**
     * 手机号登录并获取设备列表
     */
    @PostMapping("/login")
    public ApiResult<LoginResult> login(@Valid @RequestBody PhoneLoginRequest request) {
        log.info("手机号登录请求: phone={}", request.getPhone());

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

    /**
     * 查询设备列表（需要 Token）
     */
    @GetMapping("/devices")
    public ApiResult<List<LoginResult.DeviceInfo>> getDevices(
            @RequestHeader(value = "Authorization", required = false) String authorization) {

        // 提取 token
        String token = null;
        if (authorization != null && authorization.startsWith("Bearer ")) {
            token = authorization.substring(7);
        }

        if (token == null) {
            return ApiResult.error("请先登录");
        }

        // 获取设备列表
        List<Map<String, Object>> devices = wanwulianApiService.getDevices(token);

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

        return ApiResult.success(deviceList);
    }
}
