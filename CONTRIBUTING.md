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

Usa el formato `tipo/numero-descripcion`. Los tipos habituales son `feat`, `fix`, `test`, `docs`, `ci`, `refactor` y `chore`. La rama inicial `chore/base-python` se creó antes de abrir los issues.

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

Mantén cada PR centrado en un objetivo. Si modificas un algoritmo, añade pruebas unitarias de su resultado y de los casos límite. Si modificas un endpoint, comprueba con pruebas de integración las respuestas de éxito y error. Acuerda con los equipos afectados cualquier cambio en el contrato compartido.

Antes de subir la rama, reproduce los controles de [GitHub Actions](.github/workflows/ci.yml).

```bash
poetry check --lock
poetry run ruff check .
poetry run ruff format --check .
poetry run python -c "import fastapi, pydantic, uvicorn"
```

La base inicial solo contiene configuración y documentación. En cuanto haya archivos `.py` bajo control de versiones, la CI ejecutará también el siguiente comando. Ejecútalo localmente al desarrollar código Python, incluso antes de añadir los archivos a Git.

```bash
poetry run python -m pytest -q
```

Si ya hay código Python, la ausencia de pruebas hace fallar la CI. Para corregir problemas de estilo, puedes ejecutar `poetry run ruff check --fix .` y `poetry run ruff format .`. Revisa las modificaciones antes de confirmarlas.

## 5. Abrir el PR

1. Revisa los cambios con `git diff --cached` después de añadir los archivos pertinentes. Cada estudiante realiza sus propios commits con su identidad. Revisa y comprende cualquier ayuda de IA y declara su uso según el [Boletín 0](https://github.com/practicas-continuas-umu/apuntes/blob/main/content/practicas/boletin0-guia-del-curso.md).
2. Usa mensajes y títulos descriptivos siguiendo Conventional Commits. Por ejemplo, `feat(algorithms): implementa QuickSort y sus pruebas`.
3. Sube la rama con `git push -u origin HEAD` y abre un PR hacia `felipehdzc/MISUM-Equipo6-PC:main`. Si el trabajo sigue en curso, ábrelo como borrador.
4. Completa la [plantilla del PR](.github/PULL_REQUEST_TEMPLATE.md). Indica qué has probado y los resultados obtenidos. Escribe `Closes #12` para resolver un issue o `Refs #12` si el avance es parcial. Sustituye el número por el real.
5. Solicita revisión a un integrante del equipo 6. Responde a los comentarios y sube las correcciones a la misma rama. Los cambios de código posteriores a una aprobación requieren una nueva revisión.

## 6. Revisar y fusionar

| Autor interno | Revisor principal | Suplente |
| ------------- | ----------------- | -------- |
| Felipe        | Javi              | Sergio   |
| Sergio        | Felipe            | Javi     |
| Javi          | Sergio            | Felipe   |

En los PR externos, el contacto del issue coordina la revisión. Intentamos responder en 24–48 horas. Si el revisor está ausente, pide ayuda al suplente.

Quien revisa contrasta el cambio con el issue, lee el código, comprueba las pruebas y explica en GitHub qué ha verificado. Usa **Comment** para observaciones, **Request changes** para correcciones necesarias y **Approve** cuando el cambio esté listo. Autorizar la ejecución de Actions en un fork es independiente de la revisión de código.

Antes de fusionar, comprueba que se cumplen todos los criterios del equipo.

- [ ] El PR apunta a `main`, está listo para revisión y no tiene conflictos.
- [ ] Otro integrante del equipo 6 ha aprobado la versión vigente conforme a [CODEOWNERS](.github/CODEOWNERS).
- [ ] Las conversaciones están resueltas y no quedan cambios solicitados pendientes.
- [ ] La CI de la última revisión ha terminado correctamente.

Usamos **Squash and merge** con el título del PR. El autor fusiona los PR internos y el revisor del equipo 6 fusiona los externos. Comprueba el cierre del issue y elimina tu rama cuando corresponda. Conserva los enlaces al PR y a las revisiones publicadas como evidencia de tu trabajo.
