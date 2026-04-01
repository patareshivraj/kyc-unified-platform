package com.company.kyc.integration;

import com.company.kyc.dto.FraudResponseDto;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;

@Component
@RequiredArgsConstructor
public class FraudClient {

    private final RestTemplate restTemplate;

    @org.springframework.beans.factory.annotation.Value("${kyc.engine.base-url:http://localhost:8000}/ocr")
    private String FRAUD_API_URL;

    public FraudResponseDto callFraudApi(String caseId) {

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        HttpEntity<String> requestEntity = new HttpEntity<>(caseId, headers);

        ResponseEntity<FraudResponseDto> response = restTemplate.postForEntity(FRAUD_API_URL, requestEntity,
                FraudResponseDto.class);

        return response.getBody();
    }
}