# Cómo contribuir al microservicio Python

Este repositorio pertenece al equipo 6 de Prácticas Continuas de la Universidad de Murcia. Trabajamos en ramas cortas y revisamos cada cambio mediante un pull request (PR) hacia `main`.

## 1. Elegir un issue

Si vienes de otro grupo, consulta las [tareas abiertas a colaboradores](https://github.com/felipehdzc/MISUM-Equipo6-PC/issues?q=is%3Aissue%20is%3Aopen%20label%3Aexternal-contribution). Las tareas con la etiqueta `internal` corresponden al equipo 6.

- Lee los criterios de aceptación y comprueba la asignación y los comentarios.
- Comenta en el issue y espera a que el equipo confirme la asignación. Si falta información o te bloquea otra tarea, indícalo en el mismo hilo.
- Si propones una mejora o has encontrado un error, revisa los issues existentes antes de abrir uno con la plantilla correspondiente.

## 2. Crear una rama

Elige una de las dos opciones. Sustituye el número y la descripción por los de tu issue.

**Colaboradores externos.** Crea un fork en GitHub y clona tu copia. Configura el remoto `upstream` una sola vez desde la raíz de tu clon.

```bash
git remote add upstream https://github.com/felipehdzc/MISUM-Equipo6-PC.git
git fetch upstream
git switch -c feat/12-quicksort upstream/main
```

**Integrantes del equipo 6.** Desde el clon del repositorio original, crea una rama a partir de la última versión de `main`.

```bash
git fetch origin
git switch -c ci/16-pruebas-http origin/main
```

Usa el formato `tipo/numero-descripcion`. Los tipos habituales son `feat`, `fix`, `test`, `docs`, `ci`, `refactor` y `chore`. Cada rama debe tener un objetivo concreto.

## 3. Preparar el entorno

Sigue la [guía de instalación](README.md#instalación-y-configuración) para instalar Python 3.14 y Poetry 2.5.4. Desde la raíz del proyecto, utiliza un entorno dedicado.

```bash
poetry config virtualenvs.in-project true --local
poetry env use python3.14
poetry check --lock
poetry sync
```

Al actualizar la rama, ejecuta `poetry sync` si han cambiado las dependencias. Para añadir una, utiliza `poetry add` o `poetry add --group dev` y entrega juntos `pyproject.toml` y `poetry.lock`. Deja fuera del commit `.venv/`, `poetry.toml` y cualquier credencial.

## 4. Implementar y comprobar el cambio

Mantén cada PR centrado en un objetivo. Acuerda con los equipos afectados cualquier cambio en el contrato compartido. El [README](README.md) recoge las instrucciones de instalación.

### Contrato que deben cumplir los cambios de API

Consulta [el registro de algoritmos](app/algorithms/registry.py) para conocer las implementaciones disponibles. El registro y el motor pueden probarse por separado de la API. Para los cambios HTTP, revisa [las rutas de FastAPI](app/main.py) y añade o actualiza las pruebas de [integración](tests/integration/).

- El servicio Python debe utilizar el puerto `8000`. En el contenedor, Uvicorn debe escuchar en `0.0.0.0:8000`.
- `GET /health` debe devolver HTTP 200 y exactamente `{"status":"UP"}`. Mantén [la prueba de salud](tests/integration/test_health.py) y el control de salud del contenedor alineados con esa respuesta.
- `POST /api/v1/benchmark` recibe un JSON con `algorithm` y `size` (entero positivo). La respuesta de éxito contiene exactamente `language`, `algorithm`, `size`, `timeMs` y `runs`. El lenguaje es `python`, el algoritmo y el tamaño coinciden con la petición y `runs` vale 5.
- `timeMs` es la mediana de cinco mediciones en milisegundos. Debe ser un número finito y estrictamente positivo (`timeMs > 0`). Conserva la precisión de las duraciones pequeñas al generar el JSON.
- Valida `1 <= size <= algorithm.max_size` antes de llamar al motor. El límite registrado para MergeSort es de 100 000 elementos. Distingue un identificador desconocido (HTTP 400) de uno previsto en el contrato que aún no figura en `ALGORITHMS` (HTTP 501). Rechaza también los datos inválidos con HTTP 400. En todos los errores de validación o disponibilidad del algoritmo devuelve `{"error":"mensaje"}`.

### Añadir un algoritmo

1. Revisa [la arquitectura del servicio](README.md#arquitectura) y [MergeSort](app/algorithms/mergesort.py) como referencia. Implementa el algoritmo en `app/algorithms/` y usa el identificador de su issue.
2. Añade una entrada en [`ALGORITHMS`](app/algorithms/registry.py) con `Algorithm(prepare=..., run=..., max_size=...)`. Documenta el tamaño máximo y la entrada que espera el algoritmo.
3. `prepare(size)` genera una entrada nueva fuera del intervalo medido. Para las ordenaciones, reutiliza [`random_list`](app/algorithms/inputs.py). `run(data)` ejecuta el algoritmo y devuelve su resultado.
4. Reutiliza [`measure(algorithm, size)`](app/benchmark.py). El motor ya prepara los datos, cronometra solo `run` y calcula la mediana de cinco ejecuciones en milisegundos. Para informar del número de ejecuciones, usa la constante `RUNS` del mismo módulo.
5. Cubre el resultado y los casos límite en `tests/unit/`. Comprueba también el registro. Como referencia, consulta [las pruebas de MergeSort](tests/unit/test_mergesort.py) y [del registro](tests/unit/test_registry.py).
6. Para los cambios que afecten a la API, añade pruebas de éxito y error en `tests/integration/`. Comprueba el contrato con el algoritmo real. Si existía una prueba que esperaba HTTP 501 para ese identificador, actualízala. Comprueba los tiempos exactos solo con un reloj controlado.
7. Actualiza la [tabla de algoritmos](README.md#algoritmos-soportados) y los ejemplos que cambien.

### Probar el motor sin arrancar la API

Desde la raíz, ejecuta una medición de referencia con MergeSort. Este comando permite comprobar el registro y la medición incluso cuando la rama aún no expone el benchmark por HTTP.

```bash
poetry run python -c 'from app.algorithms.registry import ALGORITHMS; from app.benchmark import measure; print(measure(ALGORITHMS["mergesort"], 1000))'
```

El resultado es un tiempo en milisegundos y puede variar entre ejecuciones.

### Comprobaciones antes de subir la rama

Para una comprobación rápida de las dos suites, ejecuta `poetry run python -m pytest -q`. Para reproducir los controles de [Python checks](.github/workflows/ci.yml) y obtener los mismos informes, ejecuta estos comandos en orden desde la raíz.

```bash
poetry check --lock
poetry sync --no-interaction
poetry run ruff check .
poetry run ruff format --check .
poetry run python -c "import fastapi, pydantic, uvicorn"
poetry run python -m pytest tests/unit --cov --cov-report= --junitxml=reports/unit.xml
poetry run python -m pytest tests/integration --cov --cov-append --cov-report=term-missing --cov-report=xml --junitxml=reports/integration.xml
```

La segunda ejecución suma la cobertura de integración a la de las pruebas unitarias. GitHub Actions publica `reports/unit.xml`, `reports/integration.xml` y `coverage.xml` en el artefacto `informes-pruebas`. Si una suite no encuentra pruebas, la CI falla.

Para corregir problemas de estilo puedes ejecutar `poetry run ruff check --fix .` y `poetry run ruff format .`. Revisa las modificaciones antes de confirmarlas.

### Comprobación manual

Si modificas la API, inicia el servicio en una terminal.

```bash
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

En otra terminal, comprueba el estado del servicio. Cuando tu rama incluya el endpoint de benchmark, ejecuta también la segunda petición.

```bash
curl -i http://localhost:8000/health

curl -i -X POST http://localhost:8000/api/v1/benchmark \
  -H 'Content-Type: application/json' \
  -d '{"algorithm":"mergesort","size":1000}'
```

Si el cambio afecta a Docker, detén el servidor local para liberar el puerto y repite las peticiones contra el contenedor con el mapeo `8000:8000`. Indica qué imagen has probado.

## 5. Abrir el PR

1. Revisa los cambios con `git diff --cached` después de añadir los archivos pertinentes. Cada estudiante realiza sus propios commits con su identidad. Revisa y comprende cualquier ayuda de IA y declara su uso según el [Boletín 0](https://github.com/practicas-continuas-umu/apuntes/blob/main/content/practicas/boletin0-guia-del-curso.md).
2. Usa mensajes y títulos descriptivos siguiendo Conventional Commits. Por ejemplo, `feat(algorithms): implementa QuickSort y sus pruebas`.
3. Sube la rama con `git push -u origin HEAD` y abre un PR hacia `felipehdzc/MISUM-Equipo6-PC:main`. Si el trabajo sigue en curso, ábrelo como borrador.
4. Completa la [plantilla del PR](.github/PULL_REQUEST_TEMPLATE.md), incluidas las pruebas y el uso de IA. Sustituye `Closes #` por `Refs #N` si el avance es parcial o si quedan comprobaciones después de la fusión. Usa `Closes #N` solo cuando integrar ese PR complete todos los criterios del issue. Sustituye N por el número real.
5. Solicita revisión a un integrante del equipo 6. Responde a los comentarios y sube las correcciones a la misma rama. Los cambios de código posteriores a una aprobación requieren una nueva revisión.

Para el issue interno de MergeSort, usa siempre `Refs #N`. Se cerrará manualmente tras comprobar la imagen publicada y su integración con el frontend.

## 6. Revisar y fusionar

| Autor interno | Revisor principal | Suplente |
| ------------- | ----------------- | -------- |
| Felipe        | Javi              | Sergio   |
| Sergio        | Felipe            | Javi     |
| Javi          | Sergio            | Felipe   |

En los PR externos, el contacto del issue coordina la revisión. Intentamos responder en 24–48 horas. Si el revisor está ausente, pide ayuda al suplente.

Quien revisa contrasta el cambio con el issue, lee el código, comprueba las pruebas y explica en GitHub qué ha verificado. Usa **Comment** para observaciones, **Request changes** para correcciones necesarias y **Approve** cuando el cambio esté listo. Autorizar la ejecución de Actions en un fork es independiente de la revisión de código. Los comentarios automáticos de IA son informativos. La aprobación corresponde a otro integrante del equipo.

Antes de fusionar, comprueba que se cumplen todos los criterios del equipo.

- [ ] El PR apunta a `main`, está listo para revisión y no tiene conflictos.
- [ ] Otro integrante del equipo 6 ha aprobado la versión vigente conforme a [CODEOWNERS](.github/CODEOWNERS).
- [ ] Las conversaciones están resueltas y no quedan cambios solicitados pendientes.
- [ ] La rama está actualizada con `main` y la CI del último cambio ha terminado correctamente, incluido `Python checks`.

Usamos **Squash and merge** con el título del PR. El autor fusiona los PR internos y el revisor del equipo 6 fusiona los externos. Comprueba el estado del issue y elimina tu rama cuando corresponda. Conserva los enlaces al PR y a las revisiones publicadas como evidencia de tu trabajo.
