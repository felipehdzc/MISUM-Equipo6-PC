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

### Pruebas y cobertura

Las pruebas se dividen en dos suites:

- `tests/unit/`: algoritmos, entradas aleatorias y motor de medición.
- `tests/integration/`: endpoints de la API.

```bash
poetry run python -m pytest tests/unit
poetry run python -m pytest tests/integration
```

Para ejecutar todas y ver la cobertura de `app/`:

```bash
poetry run python -m pytest --cov --cov-report=term-missing
```

La integración continua ejecuta cada suite por separado, une su cobertura en
`coverage.xml` y publica los resultados en el artefacto `informes-pruebas`.
Puedes descargarlo desde el resumen de cada ejecución en GitHub Actions.

## Descripción

## Arquitectura

El servicio separa la API, la medición y los algoritmos:

| Módulo                        | Responsabilidad                                                     |
| ----------------------------- | ------------------------------------------------------------------- |
| `app/main.py`                 | Aplicación FastAPI y endpoints.                                     |
| `app/benchmark.py`            | Motor de medición. `measure()` devuelve la mediana en milisegundos. |
| `app/algorithms/registry.py`  | Registro `ALGORITHMS` con los algoritmos disponibles.               |
| `app/algorithms/inputs.py`    | Generación de entradas aleatorias.                                  |
| `app/algorithms/mergesort.py` | Implementación de MergeSort.                                        |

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

Permite comprobar que el microservicio está en ejecución y responde
correctamente a las peticiones HTTP.

No requiere parámetros ni cuerpo de petición.

#### Ejemplo de petición

```bash
curl -i http://localhost:8000/health
```

#### Ejemplo de respuesta

**HTTP 200 OK**

```json
{
  "status": "UP"
}
```

Este endpoint permite realizar comprobaciones de disponibilidad
desde el frontend, los contenedores Docker y los procesos de
integración y entrega continuas.

### GET /api/v1/algorithms

### POST /api/v1/benchmark

## Algoritmos soportados

| Identificador | Entrada                                         | Tamaño máximo |
| ------------- | ----------------------------------------------- | ------------- |
| `mergesort`   | Lista de enteros aleatorios entre 0 y 1.000.000 | 100.000       |

## Protocolo de medición

Cada benchmark sigue estos pasos:

1. Genera una entrada nueva del tamaño indicado.
2. Mide solo la ejecución del algoritmo con `time.perf_counter_ns()`.
3. Repite los dos pasos anteriores hasta completar cinco mediciones.
4. Calcula la mediana y la convierte de nanosegundos a milisegundos.

La mediana evita que una medición anormalmente lenta altere el resultado.

Dentro de cada proceso, los benchmarks se ejecutan de uno en uno para que dos
peticiones simultáneas no alteren sus tiempos. Los resultados dependen del
equipo, por lo que solo son comparables si se miden en condiciones similares.

## Gestión de errores

## Integración con el frontend

## Autores
