# Variáveis
COMPOSE_FILE=infrastructure/docker-compose.yaml

.PHONY: up down restart logs ps init

# Sobe o ambiente
up:
	docker compose -f $(COMPOSE_FILE) up -d

# Derruba o ambiente
down:
	docker compose -f $(COMPOSE_FILE) down

# Reinicia os serviços
restart:
	docker compose -f $(COMPOSE_FILE) restart

# Mostra os logs em tempo real
logs:
	docker compose -f $(COMPOSE_FILE) logs -f

# Lista os containers ativos
ps:
	docker compose -f $(COMPOSE_FILE) ps

# Inicializa o banco do Airflow
init:
	echo "AIRFLOW_UID=$(shell id -u)" > infrastructure/.env
	docker compose -f $(COMPOSE_FILE) up airflow-init