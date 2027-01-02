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

La integración continua ejecuta cada suite por separado, une su cobertura en `coverage.xml` y publica los resultados en el artefacto `informes-pruebas`. Puedes descargarlo desde el resumen de cada ejecución en GitHub Actions.

## Descripción

Microservicio REST desarrollado en Python con FastAPI para el proyecto global de Prácticas Continuas de la Universidad de Murcia.

Permite consultar los algoritmos disponibles y medir sus tiempos de ejecución mediante un protocolo común, facilitando la comparación de rendimiento entre diferentes lenguajes de programación.

El servicio se integra con el frontend común del proyecto y permite incorporar nuevos algoritmos mediante un registro extensible.

## Arquitectura

El servicio separa la API, la medición y los algoritmos:

| Módulo                        | Responsabilidad                                                                      |
| ----------------------------- | ------------------------------------------------------------------------------------ |
| `app/main.py`                 | Aplicación FastAPI y endpoints.                                                      |
| `app/schemas.py`              | Modelos Pydantic para validar las peticiones y estructurar las respuestas de la API. |
| `app/benchmark.py`            | Motor de medición. `measure()` devuelve la mediana en milisegundos.                  |
| `app/algorithms/registry.py`  | Registro `ALGORITHMS` con los algoritmos disponibles.                                |
| `app/algorithms/inputs.py`    | Generación de entradas aleatorias.                                                   |
| `app/algorithms/mergesort.py` | Implementación de MergeSort.                                                         |

Cada algoritmo se registra con tres datos:

- `prepare`: genera la entrada a partir del tamaño. No se mide.
- `run`: ejecuta el algoritmo con esa entrada. Es lo único que se mide.
- `max_size`: tamaño máximo recomendado para la entrada.

El motor no conoce ningún algoritmo concreto. Para añadir uno nuevo:

1. Impleméntalo en un archivo dentro de `app/algorithms/`.
2. Añádelo a `ALGORITHMS` en `app/algorithms/registry.py`.
3. Escribe sus pruebas en `tests/unit/`.

## Tecnologías

| Tecnología     | Finalidad                                          |
| -------------- | -------------------------------------------------- |
| Python 3.14    | Lenguaje de programación.                          |
| FastAPI        | Implementación de la API REST.                     |
| Pydantic       | Validación de datos y serialización de respuestas. |
| Uvicorn        | Servidor ASGI.                                     |
| Poetry         | Gestión de dependencias y entornos virtuales.      |
| Ruff           | Análisis estático y formato del código.            |
| pytest         | Pruebas unitarias y de integración.                |
| pytest-cov     | Medición de cobertura de código y ramas.           |
| GitHub Actions | Automatización de la integración continua.         |

## Ejecución local

Una vez instaladas las dependencias, ejecuta desde la raíz del proyecto:

```bash
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Durante el desarrollo puedes activar la recarga automática:

```bash
poetry run uvicorn app.main:app --reload --port 8000
```

El microservicio estará disponible en las siguientes direcciones:

| Recurso                | URL                                     |
| ---------------------- | --------------------------------------- |
| API REST               | http://localhost:8000                   |
| Estado del servicio    | http://localhost:8000/health            |
| Algoritmos disponibles | http://localhost:8000/api/v1/algorithms |
| Swagger UI             | http://localhost:8000/docs              |
| ReDoc                  | http://localhost:8000/redoc             |
| Especificación OpenAPI | http://localhost:8000/openapi.json      |

Para detener el servidor, pulsa `Ctrl+C`.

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

Devuelve los identificadores de los algoritmos implementados y
disponibles para ejecutar benchmarks, ordenados alfabéticamente.

No requiere parámetros ni cuerpo de petición.

#### Ejemplo de petición

```bash
curl -i http://localhost:8000/api/v1/algorithms
```

#### Ejemplo de respuesta

**HTTP 200 OK**

```json
{
  "algorithms": ["mergesort"]
}
```

La lista se obtiene dinámicamente del registro de algoritmos y se
actualiza automáticamente al incorporar nuevas implementaciones.

### POST /api/v1/benchmark

Ejecuta un benchmark del algoritmo solicitado y devuelve la mediana
de cinco mediciones independientes, expresada en milisegundos.

La petición debe utilizar la cabecera `Content-Type: application/json`.

#### Parámetros de entrada

| Campo       | Tipo    | Obligatorio | Descripción                                                       |
| ----------- | ------- | ----------- | ----------------------------------------------------------------- |
| `algorithm` | string  | Sí          | Identificador del algoritmo.                                      |
| `size`      | integer | Sí          | Tamaño de entrada, entre 1 y el máximo admitido por el algoritmo. |

Los identificadores contemplados en el contrato son `mergesort`,
`quicksort`, `insertionsort`, `selectionsort`, `fibonacci` y `matmul`.

Consulta `GET /api/v1/algorithms` para conocer las implementaciones
disponibles.

#### Ejemplo de petición

```bash
curl -i -X POST http://localhost:8000/api/v1/benchmark \
  -H "Content-Type: application/json" \
  -d '{"algorithm":"mergesort","size":1000}'
```

#### Ejemplo de respuesta

**HTTP 200 OK**

```json
{
  "language": "python",
  "algorithm": "mergesort",
  "size": 1000,
  "timeMs": 1.225417,
  "runs": 5
}
```

El valor de `timeMs` es ilustrativo y depende del entorno de ejecución.

#### Campos de respuesta

| Campo       | Tipo    | Descripción                                                                    |
| ----------- | ------- | ------------------------------------------------------------------------------ |
| `language`  | string  | Lenguaje del microservicio (`python`).                                         |
| `algorithm` | string  | Identificador del algoritmo ejecutado.                                         |
| `size`      | integer | Tamaño de entrada solicitado.                                                  |
| `timeMs`    | number  | Mediana de los tiempos en milisegundos. Valor finito y estrictamente positivo. |
| `runs`      | integer | Número de ejecuciones realizadas (`5`).                                        |

La generación de los datos de entrada queda excluida del intervalo
de medición.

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

El endpoint de benchmark utiliza una estructura JSON común para
comunicar errores de validación y disponibilidad de algoritmos.

| Código HTTP           | Motivo                                                                                                      |
| --------------------- | ----------------------------------------------------------------------------------------------------------- |
| `200 OK`              | Ejecución completada correctamente.                                                                         |
| `400 Bad Request`     | Petición inválida, campos ausentes, tipos incorrectos, algoritmo desconocido o tamaño fuera de los límites. |
| `501 Not Implemented` | Algoritmo contemplado en el contrato cuya implementación todavía no está disponible.                        |

### Petición inválida

```bash
curl -i -X POST http://localhost:8000/api/v1/benchmark \
  -H "Content-Type: application/json" \
  -d '{"algorithm":"mergesort","size":-1}'
```

**HTTP 400 Bad Request**

```json
{
  "error": "Petición inválida. Revisa algorithm y size."
}
```

### Tamaño superior al máximo permitido

```bash
curl -i -X POST http://localhost:8000/api/v1/benchmark \
  -H "Content-Type: application/json" \
  -d '{"algorithm":"mergesort","size":100001}'
```

**HTTP 400 Bad Request**

```json
{
  "error": "El tamaño máximo es 100000."
}
```

### Algoritmo pendiente de implementación

Mientras QuickSort no esté registrado, la siguiente petición devolverá
un error de disponibilidad.

```bash
curl -i -X POST http://localhost:8000/api/v1/benchmark \
  -H "Content-Type: application/json" \
  -d '{"algorithm":"quicksort","size":1000}'
```

**HTTP 501 Not Implemented**

```json
{
  "error": "Algoritmo pendiente de implementación."
}
```

Las peticiones inválidas se rechazan antes de ejecutar el motor de
medición.

## Integración con el frontend

## Autores
