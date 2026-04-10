# Documento de Diseño Técnico: Financial Advisor Agent

## Descripción General

El sistema es un servidor API REST construido con FastAPI que expone un agente financiero inteligente basado en el patrón ReAct (Reason + Act). El agente usa LangGraph `create_react_agent` con el modelo Gemini `gemini-2.5-flash` para razonar sobre preguntas financieras en lenguaje natural, invocando herramientas que consultan la API de Aletheia para obtener datos reales de mercado.

El patrón arquitectónico sigue exactamente el ejemplo del agente Rick and Morty (`ejemplo_agente.py`): un LLM decide cuándo y cómo llamar a las herramientas disponibles, observa los resultados y genera una respuesta final fundamentada en datos reales.

### Decisiones de diseño clave

- **Un solo archivo de entrada (`main.py`)**: Mantiene la simplicidad del proyecto. El agente, las herramientas y el servidor FastAPI se inicializan en el mismo módulo de arranque.
- **Módulo separado para herramientas (`tools.py`)**: Las herramientas de Aletheia se definen en un módulo independiente para facilitar pruebas unitarias y extensibilidad.
- **Inicialización en tiempo de arranque**: El agente LangGraph se construye una sola vez al iniciar el servidor (no por petición), lo que evita overhead de inicialización en cada llamada.
- **Temperatura 0**: Garantiza respuestas deterministas y reproducibles, crítico para asesoramiento financiero.

---

## Arquitectura

```mermaid
graph TD
    Client["Cliente HTTP"] -->|POST /ask| FastAPI
    Client -->|GET /health| FastAPI
    Client -->|GET /| FastAPI

    subgraph API_Server["API Server (main.py)"]
        FastAPI["FastAPI App"] --> AgentInvoker["Agent Invoker"]
        AgentInvoker --> LangGraph["LangGraph ReAct Agent"]
    end

    subgraph Agent["Financial Advisor Agent"]
        LangGraph --> Gemini["Gemini 2.5 Flash (LLM)"]
        Gemini -->|decide tool call| Tools
        Tools -->|tool result| Gemini
    end

    subgraph Tools["Aletheia Tools (tools.py)"]
        T1["get_stock_quote"]
        T2["get_stock_summary"]
        T3["search_stocks"]
    end

    T1 & T2 & T3 -->|HTTP GET| AletheiaAPI["Aletheia API\n(aletheiaapi.com)"]
```

**Flujo de una petición:**
1. El cliente envía `POST /ask` con `{"question": "¿Cuál es el precio de AAPL?"}`.
2. FastAPI valida el cuerpo con Pydantic y llama al agente.
3. El agente (LangGraph ReAct loop) pasa la pregunta a Gemini.
4. Gemini decide llamar a `get_stock_quote("AAPL")`.
5. La herramienta consulta Aletheia API y retorna el precio.
6. Gemini recibe el resultado y genera la respuesta final.
7. FastAPI retorna `{"question": "...", "answer": "..."}`.

---

## Componentes e Interfaces

### `tools.py` — Herramientas de Aletheia

Módulo que define las tres herramientas LangChain que el agente puede invocar.

```python
# Interfaz pública del módulo
aletheia_tools: list[BaseTool]  # Lista exportada con las 3 tools

@tool
def get_stock_quote(ticker: str) -> str: ...

@tool
def get_stock_summary(ticker: str) -> str: ...

@tool
def search_stocks(query: str) -> str: ...
```

Cada herramienta:
- Recibe parámetros tipados con type hints (requerido por LangChain `@tool`).
- Tiene un docstring claro que el LLM usa para decidir cuándo invocarla.
- Retorna siempre un `str` (éxito o mensaje de error descriptivo).
- Maneja errores HTTP (4xx/5xx) y timeouts (10s) internamente sin propagar excepciones.

### `main.py` — Servidor FastAPI + inicialización del agente

```python
# Arranque
load_dotenv()
validate_env_vars()       # Lanza ValueError si faltan claves
agent = build_agent()     # create_react_agent(llm, tools, prompt)

# Endpoints
POST /ask    -> AskRequest  -> AskResponse
GET  /health -> HealthResponse
GET  /       -> WelcomeResponse
```

### Modelos Pydantic

```python
class AskRequest(BaseModel):
    question: str  # min_length=1

class AskResponse(BaseModel):
    question: str
    answer: str

class HealthResponse(BaseModel):
    status: str  # "ok"
```

---

## Modelos de Datos

### Petición al endpoint `/ask`

```json
{
  "question": "¿Cuál es el precio actual de Tesla y Apple?"
}
```

Validación: `question` debe ser un string no vacío. FastAPI retorna HTTP 422 automáticamente si falla la validación Pydantic.

### Respuesta del endpoint `/ask`

```json
{
  "question": "¿Cuál es el precio actual de Tesla y Apple?",
  "answer": "Según los datos actuales: Tesla (TSLA) cotiza a $245.30 (+1.2%), Apple (AAPL) cotiza a $189.50 (-0.3%). Nota: Esta información es de carácter informativo y no constituye asesoramiento financiero profesional."
}
```

### Respuesta del endpoint `/health`

```json
{ "status": "ok" }
```

### Respuesta del endpoint `/`

```json
{
  "service": "Financial Advisor Agent",
  "endpoints": {
    "POST /ask": "Envía una pregunta financiera al agente",
    "GET /health": "Verifica el estado del servidor",
    "GET /": "Información del servicio"
  }
}
```

### Formato interno de respuesta de herramientas

Las herramientas retornan strings formateados para que el LLM los procese:

```
# get_stock_quote("AAPL")
"AAPL — Precio: $189.50 | Variación: -0.32% | Volumen: 52,341,200"

# get_stock_summary("AAPL")
"Apple Inc. (AAPL) — Sector: Technology | Cap. de mercado: $2.94T"

# search_stocks("electric vehicles")
"Resultados para 'electric vehicles':\n- TSLA: Tesla Inc.\n- RIVN: Rivian Automotive\n- NIO: NIO Inc.\n- LCID: Lucid Group\n- F: Ford Motor Company"

# Error HTTP
"Error al consultar Aletheia API: 404 - Símbolo 'XYZ123' no encontrado."

# Timeout
"Timeout: La API de Aletheia no respondió en 10 segundos."
```

### Variables de entorno requeridas

| Variable | Descripción | Requerida |
|---|---|---|
| `GEMINI_API_KEY` | Clave de autenticación para Google Gemini | Sí |
| `ALETHEIA_API_KEY` | Clave de autenticación para Aletheia API | Sí |
| `PORT` | Puerto del servidor (default: 8000) | No |

---

## Propiedades de Corrección

*Una propiedad es una característica o comportamiento que debe mantenerse verdadero en todas las ejecuciones válidas del sistema — esencialmente, una declaración formal sobre lo que el sistema debe hacer. Las propiedades sirven como puente entre las especificaciones legibles por humanos y las garantías de corrección verificables por máquinas.*

### Propiedad 1: Formato completo de cotización de acción

*Para cualquier* ticker de acción válido (string no vacío), cuando se invoca `get_stock_quote` con la API de Aletheia mockeada retornando datos válidos, el string retornado debe contener el precio actual, la variación porcentual y el volumen.

**Valida: Requisito 2.1**

### Propiedad 2: Formato completo de resumen fundamental

*Para cualquier* ticker de acción válido (string no vacío), cuando se invoca `get_stock_summary` con la API de Aletheia mockeada retornando datos válidos, el string retornado debe contener el nombre de la empresa, el sector y la capitalización de mercado.

**Valida: Requisito 2.2**

### Propiedad 3: Límite y formato de resultados de búsqueda

*Para cualquier* query de búsqueda (string no vacío) y cualquier número N de resultados que retorne la API mockeada (N >= 0), `search_stocks` debe retornar como máximo 5 resultados, y cada resultado debe contener un símbolo de ticker y un nombre de empresa.

**Valida: Requisito 2.3**

### Propiedad 4: Manejo seguro de errores HTTP en herramientas

*Para cualquier* herramienta del Aletheia_Client (`get_stock_quote`, `get_stock_summary`, `search_stocks`) y cualquier código de error HTTP en el rango 400–599, la herramienta debe retornar un string descriptivo sin propagar ninguna excepción no controlada.

**Valida: Requisito 2.4**

### Propiedad 5: Integridad del formato de respuesta del endpoint /ask

*Para cualquier* string de pregunta no vacío, cuando el agente está mockeado para retornar una respuesta arbitraria, `POST /ask` debe retornar HTTP 200 con un JSON que contenga exactamente los campos `question` (igual al input original) y `answer` (string no vacío).

**Valida: Requisito 4.2**

### Propiedad 6: Rechazo de inputs inválidos en /ask

*Para cualquier* petición a `POST /ask` donde el campo `question` esté ausente, sea un string vacío o sea un string compuesto únicamente de espacios en blanco, el servidor debe retornar HTTP 422.

**Valida: Requisito 4.3**

---

## Manejo de Errores

### Errores en herramientas (Aletheia_Client)

Todas las herramientas siguen el mismo patrón de manejo de errores: capturan excepciones internamente y retornan strings descriptivos. Esto es crítico porque LangGraph espera que las herramientas retornen strings, no que lancen excepciones.

```python
@tool
def get_stock_quote(ticker: str) -> str:
    try:
        r = requests.get(url, params=..., timeout=10)
        r.raise_for_status()
        # procesar y retornar datos
    except requests.exceptions.Timeout:
        return "Timeout: La API de Aletheia no respondió en 10 segundos."
    except requests.exceptions.HTTPError as e:
        return f"Error al consultar Aletheia API: {e.response.status_code} - {e.response.text}"
    except requests.exceptions.RequestException as e:
        return f"Error de conexión con Aletheia API: {str(e)}"
```

### Errores de validación en FastAPI

FastAPI maneja automáticamente los errores de validación Pydantic retornando HTTP 422 con detalles del error. No se requiere manejo manual para el campo `question`.

### Errores de arranque del servidor

La función `validate_env_vars()` se ejecuta antes de inicializar el agente. Si falta alguna variable de entorno requerida, lanza `ValueError` con un mensaje descriptivo que indica qué variable falta, interrumpiendo el arranque antes de que el servidor empiece a aceptar conexiones.

```python
def validate_env_vars():
    missing = [var for var in ["GEMINI_API_KEY", "ALETHEIA_API_KEY"] if not os.getenv(var)]
    if missing:
        raise ValueError(f"Variables de entorno requeridas no definidas: {', '.join(missing)}")
```

### Errores del agente durante una petición

Si el agente LangGraph lanza una excepción inesperada durante el procesamiento (por ejemplo, error de la API de Gemini), FastAPI retornará HTTP 500. Se puede agregar un handler global de excepciones para retornar un JSON estructurado en lugar del error por defecto.

---

## Estrategia de Testing

### Enfoque dual: tests unitarios + tests de propiedades

Se usa `pytest` como framework base y `hypothesis` como librería de property-based testing.

```
pytest
hypothesis
httpx          # para TestClient de FastAPI
```

### Tests de propiedades (Hypothesis)

Cada propiedad del documento se implementa como un test de Hypothesis con mínimo 100 iteraciones. Los tests mockean la API de Aletheia con `unittest.mock.patch` para mantener los tests rápidos y deterministas.

```python
# Ejemplo de estructura
from hypothesis import given, settings
from hypothesis import strategies as st

@given(ticker=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Lu",))))
@settings(max_examples=100)
def test_get_stock_quote_format(ticker):
    # Feature: financial-advisor-agent, Property 1: Formato completo de cotización de acción
    with patch("tools.requests.get") as mock_get:
        mock_get.return_value = mock_response({"price": 100.0, "change_pct": 1.5, "volume": 1000000})
        result = get_stock_quote.invoke({"ticker": ticker})
        assert isinstance(result, str)
        # verificar que contiene precio, variación y volumen
```

**Configuración de tags por propiedad:**
- `# Feature: financial-advisor-agent, Property 1: Formato completo de cotización de acción`
- `# Feature: financial-advisor-agent, Property 2: Formato completo de resumen fundamental`
- `# Feature: financial-advisor-agent, Property 3: Límite y formato de resultados de búsqueda`
- `# Feature: financial-advisor-agent, Property 4: Manejo seguro de errores HTTP en herramientas`
- `# Feature: financial-advisor-agent, Property 5: Integridad del formato de respuesta del endpoint /ask`
- `# Feature: financial-advisor-agent, Property 6: Rechazo de inputs inválidos en /ask`

### Tests unitarios (ejemplos específicos)

- Validación de variables de entorno (Requisitos 1.1, 1.2, 1.3)
- Timeout en herramientas (Requisito 2.5)
- Configuración del agente: modelo, temperatura, herramientas, prompt (Requisitos 3.1, 3.2, 3.3)
- Endpoints `/health` y `/` (Requisitos 5.1, 5.2)
- Configuración de puerto por defecto y desde `PORT` (Requisitos 6.2, 6.3)
- `Content-Type` de respuestas (Requisito 4.4)

### Tests de integración

- El agente invoca herramientas para preguntas sobre acciones específicas (Requisito 3.4)
- El agente usa `search_stocks` para preguntas generales de mercado (Requisito 3.5)
- El agente indica limitaciones cuando los datos son insuficientes (Requisito 3.6)

Estos tests requieren credenciales reales y se ejecutan en un entorno separado (marcados con `@pytest.mark.integration`).

### Estructura de archivos de test

```
tests/
  test_tools.py          # Tests de propiedades y unitarios para herramientas
  test_api.py            # Tests de propiedades y unitarios para endpoints FastAPI
  test_agent.py          # Tests de integración del agente (requieren credenciales)
  conftest.py            # Fixtures compartidos (mock de Aletheia, TestClient)
```
