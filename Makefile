.DEFAULT_GOAL := help

PANEL ?= src/agent_evaluation/control_panel.json

.PHONY: help
help: ## Show this help
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

.PHONY: install
install: ## Install the dependencies
	uv sync

.PHONY: test
test: ## Run the tests
	uv run pytest --disable-warnings

.PHONY: lint
lint: ## Lint
	uv run ruff check .

.PHONY: imports
imports: ## Check the import contracts
	uv run lint-imports .importlinter

.PHONY: fix
fix: ## Fix lint findings and format
	uv run ruff check --fix .
	uv run ruff format .

.PHONY: check
check: ## Lint, type-check and test
	uv run ruff check src tests
	uv run lint-imports .importlinter
	uv run ty check
	uv run pytest -q --disable-warnings

.PHONY: evaluate
evaluate: ## Evaluate a running agent: [KINDS=…] [CASES=…] [RUNS=…] [PAUSE=…] [AGENT_URL=…] [ENDPOINT=…] [MODEL=…] [OUTPUT_DIR=…] [DRY_RUN=1]
	uv run python -m agent_evaluation --panel $(PANEL) \
		$(if $(KINDS),--kinds $(KINDS)) \
		$(if $(CASES),--cases '$(CASES)') \
		$(if $(RUNS),--runs $(RUNS)) \
		$(if $(PAUSE),--pause $(PAUSE)) \
		$(if $(AGENT_URL),--agent-url $(AGENT_URL)) \
		$(if $(ENDPOINT),--endpoint $(ENDPOINT)) \
		$(if $(MODEL),--model $(MODEL)) \
		$(if $(OUTPUT_DIR),--output-dir $(OUTPUT_DIR)) \
		$(if $(DRY_RUN),--dry-run)
