# Documento de Requisitos

## Introducción

Este documento describe los requisitos para un servidor API de asesor financiero inteligente construido con FastAPI y un agente ReAct basado en LangGraph + Gemini. El agente consulta la API de Aletheia (https://aletheiaapi.com/) para obtener datos financieros en tiempo real y responde preguntas del usuario sobre inversiones en la bolsa de valores, recomendaciones de acciones y análisis de mercado.

El sistema sigue el mismo patrón arquitectónico del agente Rick and Morty de ejemplo: un LLM (Gemini) decide cuándo y cómo llamar a las herramientas disponibles para responder preguntas del usuario.

## Glosario

- **Financial_Advisor_Agent**: El agente ReAct construido con LangGraph y Gemini que razona sobre datos financieros.
- **API_Server**: El servidor HTTP construido con FastAPI y uvicorn que expone el agente como endpoints REST.
- **Aletheia_Client**: El módulo de herramientas que realiza llamadas HTTP a la API de Aletheia usando `requests`.
- **Aletheia_API**: La API externa en https://aletheiaapi.com/ que provee datos financieros.
- **Tool**: Función Python decorada con `@tool` de LangChain que el agente puede invocar.
- **Pregunta_Financiera**: Consulta del usuario en lenguaje natural sobre inversiones, acciones o mercado.
- **Respuesta_Financiera**: Texto generado por el agente con análisis o recomendaciones basadas en datos reales.
- **GEMINI_API_KEY**: Variable de entorno con la clave de autenticación para la API de Google Gemini.
- **ALETHEIA_API_KEY**: Variable de entorno con la clave de autenticación para la API de Aletheia.

---

## Requisitos

### Requisito 1: Configuración del entorno

**User Story:** Como desarrollador, quiero que el servidor cargue su configuración desde variables de entorno, para que las credenciales no estén hardcodeadas en el código.

#### Criterios de Aceptación

1. THE API_Server SHALL cargar `GEMINI_API_KEY` y `ALETHEIA_API_KEY` desde el archivo `.env` usando `python-dotenv` al iniciar.
2. IF `GEMINI_API_KEY` no está definida al iniciar, THEN THE API_Server SHALL lanzar un error descriptivo e interrumpir el arranque.
3. IF `ALETHEIA_API_KEY` no está definida al iniciar, THEN THE API_Server SHALL lanzar un error descriptivo e interrumpir el arranque.

---

### Requisito 2: Herramientas de consulta a la API de Aletheia

**User Story:** Como agente financiero, quiero poder consultar datos de acciones y mercado desde la API de Aletheia, para que mis respuestas estén basadas en información real y actualizada.

#### Criterios de Aceptación

1. THE Aletheia_Client SHALL exponer una Tool llamada `get_stock_quote` que reciba un símbolo de acción (ticker) y retorne el precio actual, variación porcentual y volumen.
2. THE Aletheia_Client SHALL exponer una Tool llamada `get_stock_summary` que reciba un símbolo de acción y retorne un resumen fundamental de la empresa (nombre, sector, capitalización de mercado).
3. THE Aletheia_Client SHALL exponer una Tool llamada `search_stocks` que reciba un término de búsqueda en texto libre y retorne una lista de hasta 5 símbolos de acciones relevantes con sus nombres.
4. WHEN una llamada a la Aletheia_API retorna un código HTTP 4xx o 5xx, THEN THE Aletheia_Client SHALL retornar un mensaje de error descriptivo en lugar de lanzar una excepción no controlada.
5. WHEN una llamada a la Aletheia_API excede 10 segundos sin respuesta, THEN THE Aletheia_Client SHALL retornar un mensaje de timeout descriptivo.

---

### Requisito 3: Agente financiero ReAct

**User Story:** Como usuario, quiero hacer preguntas en lenguaje natural sobre inversiones, para que el agente razone y consulte datos reales antes de responderme.

#### Criterios de Aceptación

1. THE Financial_Advisor_Agent SHALL usar el modelo `gemini-2.5-flash` con temperatura 0 para garantizar respuestas deterministas y precisas.
2. THE Financial_Advisor_Agent SHALL tener acceso a todas las Tools definidas en el Aletheia_Client.
3. THE Financial_Advisor_Agent SHALL incluir un prompt de sistema que lo instruya a actuar como asesor financiero, usar siempre las herramientas disponibles antes de responder, y aclarar que sus respuestas son informativas y no constituyen asesoramiento financiero profesional.
4. WHEN el usuario hace una pregunta sobre una acción específica, THE Financial_Advisor_Agent SHALL invocar al menos una Tool antes de generar la respuesta final.
5. WHEN el usuario hace una pregunta general sobre el mercado, THE Financial_Advisor_Agent SHALL usar `search_stocks` para identificar acciones relevantes y luego consultar datos concretos.
6. IF la Aletheia_API no retorna datos suficientes para responder la pregunta, THEN THE Financial_Advisor_Agent SHALL indicar explícitamente la limitación y ofrecer lo que sí pudo obtener.

---

### Requisito 4: Endpoint de consulta al agente

**User Story:** Como cliente de la API, quiero enviar preguntas financieras vía HTTP POST y recibir la respuesta del agente, para integrar el asesor en cualquier aplicación.

#### Criterios de Aceptación

1. THE API_Server SHALL exponer un endpoint `POST /ask` que acepte un cuerpo JSON con el campo `question` (string no vacío).
2. WHEN se recibe una petición válida en `POST /ask`, THE API_Server SHALL invocar al Financial_Advisor_Agent con la pregunta y retornar un JSON con el campo `answer` (string) y el campo `question` (string) con la pregunta original.
3. IF el campo `question` está vacío o ausente en la petición, THEN THE API_Server SHALL retornar HTTP 422 con un mensaje de validación descriptivo.
4. THE API_Server SHALL retornar las respuestas con `Content-Type: application/json` y codificación UTF-8.
5. WHILE el Financial_Advisor_Agent está procesando una petición, THE API_Server SHALL mantener la conexión abierta hasta recibir la respuesta completa del agente.

---

### Requisito 5: Endpoint de salud del servidor

**User Story:** Como operador del sistema, quiero verificar que el servidor está activo y el agente está inicializado, para monitorear el estado del servicio.

#### Criterios de Aceptación

1. THE API_Server SHALL exponer un endpoint `GET /health` que retorne HTTP 200 con un JSON `{"status": "ok"}` cuando el servidor esté operativo.
2. THE API_Server SHALL exponer un endpoint `GET /` que retorne HTTP 200 con un JSON de bienvenida que incluya el nombre del servicio y los endpoints disponibles.

---

### Requisito 6: Configuración del servidor HTTP

**User Story:** Como desarrollador, quiero que el servidor sea ejecutable directamente con Python, para simplificar el arranque en desarrollo y producción.

#### Criterios de Aceptación

1. THE API_Server SHALL poder iniciarse ejecutando `python main.py` directamente, usando uvicorn programáticamente.
2. THE API_Server SHALL escuchar en el host `0.0.0.0` y el puerto `8000` por defecto.
3. WHERE la variable de entorno `PORT` esté definida, THE API_Server SHALL usar ese valor como puerto en lugar del valor por defecto.
