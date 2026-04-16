package cn.future.openclaw.mcp.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * Web 配置类
 */
@Configuration
public class WebConfig implements WebMvcConfigurer {

    private final HttpHeaderInterceptor httpHeaderInterceptor;

    public WebConfig(HttpHeaderInterceptor httpHeaderInterceptor) {
        this.httpHeaderInterceptor = httpHeaderInterceptor;
    }

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(httpHeaderInterceptor)
                .addPathPatterns("/**"); // 拦截所有路径
    }
}
