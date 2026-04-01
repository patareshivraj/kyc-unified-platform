.PHONY: all build start stop logs clean

all: build start

build:
	docker-compose build

start:
	docker-compose up -d

stop:
	docker-compose down

logs:
	docker-compose logs -f

logs-engine:
	docker-compose logs -f kyc-engine

logs-java:
	docker-compose logs -f kyc-orchestrator

clean:
	docker-compose down -v --rmi all
