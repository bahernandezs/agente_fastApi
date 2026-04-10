# Plan de Implementación: Financial Advisor Agent

## Descripción General

Implementación incremental de un servidor FastAPI con un agente financiero ReAct (LangGraph + Gemini) que consulta la API de Aletheia. Se construye de afuera hacia adentro: primero las herramientas, luego el agente, luego el servidor, y finalmente los tests.

## Tareas

- [x] 1. Configurar estructura del proyecto y dependencias
  - Crear `requirements.txt` con las dependencias: `fastapi`, `uvicorn`, `langgraph`, `langchain-core`, `langchain-google-genai`, `requests`, `python-dotenv`, `pytest`, `hypothesis`, `httpx`
  - Crear archivo vacío `tools.py` y `main.py` para establecer la estructura del proyecto
  - _Requisitos: 1.1_

- [x] 2. Implementar herramientas de Aletheia (`tools.py`)
  - [x] 2.1 Implementar `get_stock_quote`
    - Decorar con `@tool`, recibir `ticker: str`, retornar string con precio, variación porcentual y volumen
    - Manejar errores HTTP (4xx/5xx), timeout de 10s y errores de conexión retornando strings descriptivos
    - _Requisitos: 2.1, 2.4, 2.5_

  - [ ]* 2.2 Escribir test de propiedad para `get_stock_quote`
    - **Propiedad 1: Formato completo de cotización de acción**
    - **Valida: Requisito 2.1**
    - Crear `tests/conftest.py` con fixtures compartidos (mock de Aletheia, TestClient)
    - Crear `tests/test_tools.py` con el test usando `hypothesis` y `unittest.mock.patch`

  - [x] 2.3 Implementar `get_stock_summary`
    - Decorar con `@tool`, recibir `ticker: str`, retornar string con nombre de empresa, sector y capitalización de mercado
    - Manejar errores HTTP, timeout y conexión con el mismo patrón que `get_stock_quote`
    - _Requisitos: 2.2, 2.4, 2.5_

  - [ ]* 2.4 Escribir test de propiedad para `get_stock_summary`
    - **Propiedad 2: Formato completo de resumen fundamental**
    - **Valida: Requisito 2.2**

  - [x] 2.5 Implementar `search_stocks`
    - Decorar con `@tool`, recibir `query: str`, retornar lista de hasta 5 resultados con ticker y nombre
    - Manejar errores HTTP, timeout y conexión con el mismo patrón
    - _Requisitos: 2.3, 2.4, 2.5_

  - [ ]* 2.6 Escribir test de propiedad para `search_stocks`
    - **Propiedad 3: Límite y formato de resultados de búsqueda**
    - **Valida: Requisito 2.3**

  - [ ]* 2.7 Escribir test de propiedad para manejo de errores HTTP en herramientas
    - **Propiedad 4: Manejo seguro de errores HTTP en herramientas**
    - **Valida: Requisito 2.4**
    - Cubrir los tres tools con códigos HTTP en rango 400–599

  - [x] 2.8 Exportar lista `aletheia_tools` desde `tools.py`
    - Definir `aletheia_tools: list = [get_stock_quote, get_stock_summary, search_stocks]`
    - _Requisitos: 2.1, 2.2, 2.3_

- [x] 3. Checkpoint — Verificar herramientas
  - Asegurarse de que todos los tests de `tests/test_tools.py` pasen. Consultar al usuario si surgen dudas.

- [x] 4. Implementar servidor FastAPI y agente (`main.py`)
  - [x] 4.1 Implementar `validate_env_vars()`
    - Verificar que `GEMINI_API_KEY` y `ALETHEIA_API_KEY` estén definidas
    - Lanzar `ValueError` con mensaje descriptivo si alguna falta
    - _Requisitos: 1.1, 1.2, 1.3_

  - [x] 4.2 Implementar `build_agent()`
    - Inicializar `ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)`
    - Crear el agente con `create_react_agent(llm, aletheia_tools, prompt=SYSTEM_PROMPT)`
    - El `SYSTEM_PROMPT` debe instruir al agente a actuar como asesor financiero, usar siempre las herramientas y aclarar que sus respuestas son informativas
    - _Requisitos: 3.1, 3.2, 3.3_

  - [x] 4.3 Definir modelos Pydantic y endpoints FastAPI
    - Definir `AskRequest(question: str)` con `min_length=1`, `AskResponse`, `HealthResponse`
    - Implementar `POST /ask`: invocar agente, retornar `{"question": ..., "answer": ...}`
    - Implementar `GET /health`: retornar `{"status": "ok"}`
    - Implementar `GET /`: retornar JSON de bienvenida con nombre del servicio y endpoints disponibles
    - _Requisitos: 4.1, 4.2, 4.3, 4.4, 5.1, 5.2_

  - [x] 4.4 Configurar arranque con uvicorn
    - Leer `PORT` desde variables de entorno con fallback a `8000`
    - Llamar `uvicorn.run(app, host="0.0.0.0", port=port)` en el bloque `if __name__ == "__main__"`
    - Llamar `validate_env_vars()` y `build_agent()` antes de iniciar uvicorn
    - _Requisitos: 6.1, 6.2, 6.3_

- [x] 5. Implementar tests del servidor (`tests/test_api.py`)
  - [x] 5.1 Escribir tests unitarios para `validate_env_vars`
    - Verificar que lanza `ValueError` cuando falta `GEMINI_API_KEY`
    - Verificar que lanza `ValueError` cuando falta `ALETHEIA_API_KEY`
    - Verificar que no lanza excepción cuando ambas están presentes
    - _Requisitos: 1.2, 1.3_

  - [ ]* 5.2 Escribir test de propiedad para integridad del formato de respuesta de `/ask`
    - **Propiedad 5: Integridad del formato de respuesta del endpoint /ask**
    - **Valida: Requisito 4.2**
    - Mockear el agente para retornar respuestas arbitrarias y verificar estructura JSON

  - [ ]* 5.3 Escribir test de propiedad para rechazo de inputs inválidos en `/ask`
    - **Propiedad 6: Rechazo de inputs inválidos en /ask**
    - **Valida: Requisito 4.3**
    - Generar strings vacíos y strings de solo espacios con `hypothesis`

  - [ ]* 5.4 Escribir tests unitarios para endpoints `/health` y `/`
    - Verificar HTTP 200 y estructura de respuesta de ambos endpoints
    - _Requisitos: 5.1, 5.2_

- [x] 6. Checkpoint final — Verificar suite completa
  - Asegurarse de que todos los tests en `tests/` pasen. Consultar al usuario si surgen dudas.

## Notas

- Las tareas marcadas con `*` son opcionales y pueden omitirse para un MVP más rápido
- Cada tarea referencia requisitos específicos para trazabilidad
- Los tests de integración (Requisitos 3.4, 3.5, 3.6) requieren credenciales reales y se implementan en `tests/test_agent.py` marcados con `@pytest.mark.integration`; están fuera del alcance de este plan de tareas automatizadas
- Los tests de propiedades usan `hypothesis` con mocks de Aletheia para mantenerlos rápidos y deterministas
