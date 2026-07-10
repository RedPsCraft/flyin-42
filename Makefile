## ============================================================
##  Fly-in — Simulation de Routage de Drones
##  Makefile — 42 cursus
## ============================================================

PYTHON      ?= python3
PIP         ?= $(PYTHON) -m pip
VENV_DIR    := .venv
VENV_PY     := $(VENV_DIR)/bin/python
VENV_PIP    := $(VENV_DIR)/bin/pip

SRC_DIR     := src
TESTS_DIR   := tests

MAP         ?=

MYPY_FLAGS  := --warn-return-any \
               --warn-unused-ignores \
               --ignore-missing-imports \
               --disallow-untyped-defs \
               --check-untyped-defs

SRC_FILES   := $(wildcard $(SRC_DIR)/*.py)

.PHONY: all install run debug clean test lint lint-strict fclean re help

all: install

## ---------------------------------------------------------
## install : installation des dépendances (venv + pip)
## ---------------------------------------------------------
install:
	@echo "Creating virtual environment in $(VENV_DIR)..."
	$(PYTHON) -m venv $(VENV_DIR)
	$(VENV_PIP) install --upgrade pip
	@if [ -f requirements.txt ]; then \
		$(VENV_PIP) install -r requirements.txt ; \
	else \
		$(VENV_PIP) install flake8 mypy pytest ; \
	fi
	@echo "Installation terminée. Active l'environnement avec: source $(VENV_DIR)/bin/activate"

## ---------------------------------------------------------
## run : exécution du script principal
##       sans MAP : ouvre le menu de sélection de carte
##       usage: make run MAP=maps/easy/01_linear_path.txt  (optionnel)
## ---------------------------------------------------------
run:
	$(VENV_PY) $(SRC_DIR)/main.py $(MAP)

## ---------------------------------------------------------
## debug : exécution en mode debug (pdb)
##       sans MAP : ouvre le menu de sélection de carte
##       usage: make debug MAP=maps/easy/01_linear_path.txt  (optionnel)
## ---------------------------------------------------------
debug:
	$(VENV_PY) -m pdb $(SRC_DIR)/main.py $(MAP)

## ---------------------------------------------------------
## clean : nettoyage des caches Python
## ---------------------------------------------------------
clean:
	rm -rf __pycache__ .mypy_cache .pytest_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

## ---------------------------------------------------------
## fclean : clean + suppression de l'environnement virtuel
## ---------------------------------------------------------
fclean: clean
	rm -rf $(VENV_DIR)

## ---------------------------------------------------------
## re : reconstruction complète
## ---------------------------------------------------------
re: fclean install

## ---------------------------------------------------------
## test : exécution des tests unitaires (pytest)
## ---------------------------------------------------------
test:
	PYTHONPATH=$(SRC_DIR) $(VENV_PY) -m pytest $(TESTS_DIR)

## ---------------------------------------------------------
## lint : flake8 + mypy (flags requis par le sujet)
## ---------------------------------------------------------
lint:
	$(VENV_PY) -m flake8 $(SRC_FILES)
	$(VENV_PY) -m mypy $(MYPY_FLAGS) $(SRC_FILES)

## ---------------------------------------------------------
## lint-strict (optionnel) : mypy --strict
## ---------------------------------------------------------
lint-strict:
	$(VENV_PY) -m mypy --strict $(SRC_FILES)

## ---------------------------------------------------------
## help : liste des règles disponibles
## ---------------------------------------------------------
help:
	@echo "Règles disponibles :"
	@echo "  install      - installe les dépendances (venv + pip)"
	@echo "  run          - lance le menu de sélection de carte (ou MAP=<fichier>)"
	@echo "  debug        - idem via pdb (ou MAP=<fichier>)"
	@echo "  clean        - supprime les caches Python"
	@echo "  fclean       - clean + supprime le venv"
	@echo "  re           - fclean puis install"
	@echo "  test         - exécute les tests unitaires (pytest)"
	@echo "  lint         - flake8 + mypy (flags obligatoires)"
	@echo "  lint-strict  - mypy --strict (bonus)"