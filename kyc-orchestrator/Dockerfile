# ============================================================================
# Spring Boot KYC Backend - Multi-stage Build
# ============================================================================

# Stage 1: Build
FROM maven:3.9-eclipse-temurin-17 AS builder

WORKDIR /build

# Copy Maven configuration and source
COPY pom.xml .
COPY .mvn .mvn
COPY mvnw .
COPY mvnw.cmd .
COPY src src/

# Build application
RUN ./mvnw clean package -DskipTests -q

# Stage 2: Runtime
FROM eclipse-temurin:17-jdk-alpine

WORKDIR /app

# Install curl for health checks
RUN apk add --no-cache curl

# Copy built JAR from builder stage
COPY --from=builder /build/target/*.jar app.jar

# Create non-root user
RUN addgroup -g 1000 kyc && \
    adduser -D -u 1000 -G kyc kyc && \
    chown -R kyc:kyc /app

USER kyc

# Expose port
EXPOSE ${SPRING_PORT:-5000}

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:${SPRING_PORT:-5000}/api/kyc/health || exit 1

# Run application
ENTRYPOINT ["java", "-jar", "app.jar"]
