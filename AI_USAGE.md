# AI_USAGE.md — Declaración de uso de IA

## Política aplicada

Conforme a la política del curso (Sección 8), se declara el uso de IA por componente:

---

## Generado con IA (Claude)

| Componente | Descripción |
|---|---|
| Frontend React | Estructura de componentes, estilos, lógica de UI, integración con API |
| API FastAPI | Endpoints REST, estructura de routers, esquemas Pydantic |
| Esquema SQL DuckDB | DDL del esquema estrella (tablas de hechos y dimensiones) |


---

## Trabajo propio (autor)

| Componente | Descripción |
|---|---|
| Selección del dataset | Decisión justificada: Billboard Hot 100 + criterios de riqueza y preguntas de negocio |
| EDA | Análisis exploratorio: distribuciones, outliers, correlaciones, hallazgos que guían el modelado |
| Diseño del warehouse | Decisiones de granularidad, elección de dimensiones, justificación del esquema estrella |
| Pipeline de preprocesamiento | Decisiones de encoding, imputación, escalado y justificación de cada una |
| Decisiones de modelado | Elección de algoritmos, justificación de métricas, manejo de desbalance de clases |
| Evaluación y límites | Interpretación de métricas, análisis de errores, limitaciones honestas del modelo |

---

## Herramientas utilizadas

- **Claude (Anthropic)** — generación de código de infraestructura y frontend
- **Jupyter Notebook** — EDA interactivo
- **scikit-learn docs** — referencia para hiperparámetros

---

