.PHONY: up down build test dry

# Load secrets from macOS Keychain
define load_secrets
	$(eval export THREADS_ACCESS_TOKEN=$(shell security find-generic-password -s "threadspub" -a "THREADS_ACCESS_TOKEN" -w 2>/dev/null))
	$(eval export THREADS_USER_ID=$(shell security find-generic-password -s "threadspub" -a "THREADS_USER_ID" -w 2>/dev/null))
	$(eval export VAULT_HOST_PATH=$(shell security find-generic-password -s "threadspub" -a "VAULT_HOST_PATH" -w 2>/dev/null))
endef

up: ## Start in production mode
	$(load_secrets)
	docker compose up -d

build: ## Build and start in production mode
	$(load_secrets)
	docker compose up --build -d

down: ## Stop all services
	$(load_secrets)
	docker compose down

dry: ## Start in dry-run mode (no real API calls, separate SQLite DB)
	$(load_secrets)
	DRY_RUN=true docker compose up -d

test: ## Run test suite
	$(load_secrets)
	docker compose run --rm web sh -c "pip install -e '.[dev]' -q && pytest -v"


help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

.DEFAULT_GOAL := help
