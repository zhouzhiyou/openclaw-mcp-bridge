package cn.future.openclaw.mcp.service;

import cn.hutool.core.util.StrUtil;
import cn.hutool.json.JSONObject;
import cn.hutool.json.JSONUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 万物连 API 服务
 * 调用万物连项目的用户登录和设备查询接口
 */
@Service
@Slf4j
public class WanwulianApiService {

    @Value("${wanwulian.base-url}")
    private String baseUrl;

    @Value("${wanwulian.api-prefix}")
    private String apiPrefix;

    private final RestTemplate restTemplate;

    public WanwulianApiService(RestTemplate restTemplate) {
        this.restTemplate = restTemplate;
    }

    /**
     * 发送手机验证码
     */
    public boolean sendPhoneCaptcha(String phone) {
        String url = baseUrl + apiPrefix + "/user/getPhoneCaptcha";
        log.info("发送验证码请求: phone={}", phone);

        try {
            Map<String, String> body = new HashMap<>();
            body.put("phone", phone);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);

            HttpEntity<Map<String, String>> entity = new HttpEntity<>(body, headers);
            ResponseEntity<String> response = restTemplate.postForEntity(url, entity, String.class);

            if (response.getStatusCode() == HttpStatus.OK) {
                JSONObject result = JSONUtil.parseObj(response.getBody());
                // 万物连响应格式: {"code":200,"message":"发送成功"}
                int code = result.getInt("code", -1);
                boolean success = code == 200 || result.getBool("success", false);
                log.info("发送验证码结果: code={}, success={}", code, success);
                return success;
            }
        } catch (Exception e) {
            log.error("发送验证码失败: {}", e.getMessage());
        }
        return false;
    }

    /**
     * 手机号验证码登录
     * @return 登录成功返回 token，失败返回 null
     */
    public String loginByPhone(String phone, String captcha) {
        String url = baseUrl + apiPrefix + "/user/login/phone";
        log.info("手机号登录请求: phone={}", phone);

        try {
            Map<String, String> body = new HashMap<>();
            body.put("phone", phone);
            body.put("captcha", captcha);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);

            HttpEntity<Map<String, String>> entity = new HttpEntity<>(body, headers);
            ResponseEntity<String> response = restTemplate.postForEntity(url, entity, String.class);

            if (response.getStatusCode() == HttpStatus.OK) {
                JSONObject result = JSONUtil.parseObj(response.getBody());
                // 万物连响应格式: {"code":200,"data":{...},"message":"xxx"}
                int code = result.getInt("code", -1);
                boolean success = code == 200 || result.getBool("success", false);
                if (success) {
                    JSONObject data = result.getJSONObject("data");
                    if (data != null) {
                        String token = data.getStr("token");
                        log.info("登录成功: token={}", token != null ? token.substring(0, Math.min(10, token.length())) + "..." : "null");
                        return token;
                    }
                }
                log.warn("登录失败: code={}, message={}", code, result.getStr("message"));
            }
        } catch (Exception e) {
            log.error("登录请求失败: {}", e.getMessage());
        }
        return null;
    }

    /**
     * 查询用户设备列表
     * @param token 用户登录 token
     * @return 设备列表
     */
    public List<Map<String, Object>> getDevices(String token) {
        String url = baseUrl + apiPrefix + "/device/page?pageNo=1&pageSize=100";
        log.info("查询设备列表请求");

        try {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            // 万物连使用 gogptauthorization 作为 token header
            headers.set("gogptauthorization", token);

            HttpEntity<Void> entity = new HttpEntity<>(headers);
            ResponseEntity<String> response = restTemplate.exchange(url, HttpMethod.GET, entity, String.class);

            if (response.getStatusCode() == HttpStatus.OK) {
                JSONObject result = JSONUtil.parseObj(response.getBody());
                // 万物连响应格式: {"code":200,"data":{...},"message":"xxx"}
                int code = result.getInt("code", -1);
                boolean success = code == 200 || result.getBool("success", false);
                if (success) {
                    JSONObject data = result.getJSONObject("data");
                    if (data != null) {
                        List<Map> list = data.getBeanList("list", Map.class);
                        log.info("查询到 {} 个设备", list.size());
                        return (List<Map<String, Object>>) (List<?>) list;
                    }
                }
                log.warn("查询设备失败: code={}, message={}", code, result.getStr("message"));
            }
        } catch (Exception e) {
            log.error("查询设备请求失败: {}", e.getMessage());
        }
        return List.of();
    }

    /**
     * 验证 token 是否有效
     */
    public boolean validateToken(String token) {
        if (StrUtil.isEmpty(token)) {
            return false;
        }
        // 通过查询设备来验证 token 是否有效
        String url = baseUrl + apiPrefix + "/device/page?pageNo=1&pageSize=1";
        try {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            // 万物连使用 gogptauthorization 作为 token header
            headers.set("gogptauthorization", token);

            HttpEntity<Void> entity = new HttpEntity<>(headers);
            ResponseEntity<String> response = restTemplate.exchange(url, HttpMethod.GET, entity, String.class);

            if (response.getStatusCode() == HttpStatus.OK) {
                JSONObject result = JSONUtil.parseObj(response.getBody());
                int code = result.getInt("code", -1);
                return code == 200 || result.getBool("success", false);
            }
        } catch (Exception e) {
            log.debug("Token 验证失败: {}", e.getMessage());
        }
        return false;
    }
}
