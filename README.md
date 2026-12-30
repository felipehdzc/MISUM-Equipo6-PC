# MISUM-Equipo6-PC

## Instalación y configuración

### Requisitos previos

- Python 3.14
- Poetry 2.5.4
- Git

### Instalación de Poetry

En Ubuntu o WSL se recomienda instalar Poetry mediante `pipx`.

```bash
sudo apt update
sudo apt install pipx
pipx ensurepath
```

Reinicia la terminal e instala Poetry.

```bash
pipx install "poetry==2.5.4" --python python3.14
```

Comprueba la instalación.

```bash
python3.14 --version
poetry --version
```

### Configuración del proyecto

Clona el repositorio y accede al directorio del proyecto.

```bash
git clone https://github.com/felipehdzc/MISUM-Equipo6-PC.git
cd MISUM-Equipo6-PC
```

Configura el entorno virtual dentro del proyecto e instala las dependencias
de producción y desarrollo.

```bash
poetry config virtualenvs.in-project true --local
poetry env use python3.14
poetry sync
```

Poetry creará automáticamente el entorno virtual `.venv` e instalará
las versiones especificadas en `poetry.lock`.

### Comprobaciones de calidad

Antes de realizar un pull request, ejecuta las mismas comprobaciones
que el pipeline de integración continua.

```bash
poetry check --lock
poetry run ruff check .
poetry run ruff format --check .
poetry run python -m pytest -q
```

Para aplicar las correcciones automáticas y formatear el código:

```bash
poetry run ruff check --fix .
poetry run ruff format .
```

## Descripción

## Arquitectura

El servicio separa la API, la medición y los algoritmos:

| Módulo | Responsabilidad |
| ------ | --------------- |
| `app/main.py` | Aplicación FastAPI y endpoints. |
| `app/benchmark.py` | Motor de medición. `measure()` devuelve la mediana en milisegundos. |
| `app/algorithms/registry.py` | Registro `ALGORITHMS` con los algoritmos disponibles. |
| `app/algorithms/inputs.py` | Generación de entradas aleatorias. |
| `app/algorithms/mergesort.py` | Implementación de MergeSort. |

Cada algoritmo se registra con tres datos:

- `prepare`: genera la entrada a partir del tamaño. No se mide.
- `run`: ejecuta el algoritmo con esa entrada. Es lo único que se mide.
- `max_size`: tamaño máximo recomendado para la entrada.

El motor no conoce ningún algoritmo concreto. Para añadir uno nuevo:

1. Impleméntalo en un archivo dentro de `app/algorithms/`.
2. Añádelo a `ALGORITHMS` en `app/algorithms/registry.py`.
3. Escribe sus pruebas en `tests/unit/`.

## Tecnologías

## Contrato de la API

### GET /health

### GET /api/v1/algorithms

### POST /api/v1/benchmark

## Algoritmos soportados

## Protocolo de medición

## Gestión de errores

## Integración con el frontend

## Autores
