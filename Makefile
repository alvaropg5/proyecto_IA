.PHONY: setup run clean

#Crea el entorno virtual e instala dependencias
setup:
	@echo "=== Configurando entorno de Metrorrey ==="
	@if [ ! -d ".venv" ]; then \
		echo "Creando entorno virtual..."; \
		python3 -m venv .venv; \
	else \
		echo "El entorno virtual ya existe."; \
	fi
	@echo "Actualizando pip e instalando dependencias..."
	.venv/bin/python -m pip install --upgrade pip
	.venv/bin/python -m pip install -r requirements.txt
	@echo "=== Instalacion completada. Ya puedes ejecutar: make run ==="

#Ejecuta la interfaz
run:
	@if [ ! -f ".venv/bin/python" ]; then \
		echo "[AVISO] El entorno virtual no esta configurado."; \
		echo "Ejecuta primero: make setup"; \
		exit 1; \
	fi
	@echo "Iniciando Metrorrey..."
	.venv/bin/python src/interface.py

#Elimina el entorno virtual y los archivos de caché
clean:
	rm -rf .venv src/__pycache__ scripts/__pycache__