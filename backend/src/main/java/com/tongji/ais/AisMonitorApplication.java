package com.tongji.ais;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
@MapperScan("com.tongji.ais.mapper")
public class AisMonitorApplication {

    public static void main(String[] args) {
        SpringApplication.run(AisMonitorApplication.class, args);
    }
}
