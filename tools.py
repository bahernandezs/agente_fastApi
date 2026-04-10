# tools.py
import requests
from langchain_core.tools import tool

POKEAPI_BASE = "https://pokeapi.co/api/v2"


@tool
def get_pokemon(name: str) -> str:
    """Obtiene información básica de un Pokémon por su nombre o número de ID.

    Consulta la PokeAPI para obtener el tipo, altura, peso y habilidades del Pokémon.

    Args:
        name: Nombre del Pokémon en minúsculas o su número de ID (e.g. 'pikachu', 'charizard', '25').

    Returns:
        String con los datos del Pokémon, o un mensaje de error descriptivo.
        Ejemplo: "Pikachu — Tipos: electric | Altura: 0.4m | Peso: 6.0kg | Habilidades: static, lightning-rod"
    """
    url = f"{POKEAPI_BASE}/pokemon/{name.lower().strip()}"
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 404:
            return f"No se encontró el Pokémon '{name}'."
        r.raise_for_status()
        data = r.json()

        types = ", ".join(t["type"]["name"] for t in data["types"])
        height = data["height"] / 10  # decímetros → metros
        weight = data["weight"] / 10  # hectogramos → kg
        abilities = ", ".join(a["ability"]["name"] for a in data["abilities"])

        return (
            f"{data['name'].capitalize()} — "
            f"Tipos: {types} | "
            f"Altura: {height}m | "
            f"Peso: {weight}kg | "
            f"Habilidades: {abilities}"
        )
    except requests.exceptions.Timeout:
        return "Timeout: La PokeAPI no respondió en 10 segundos."
    except requests.exceptions.HTTPError as e:
        return f"Error al consultar PokeAPI: {e.response.status_code} - {e.response.text}"
    except requests.exceptions.RequestException as e:
        return f"Error de conexión con PokeAPI: {str(e)}"


@tool
def get_pokemon_species(name: str) -> str:
    """Obtiene información de la especie de un Pokémon: descripción, hábitat y tasa de captura.

    Args:
        name: Nombre del Pokémon en minúsculas (e.g. 'bulbasaur', 'mewtwo').

    Returns:
        String con descripción de la especie, hábitat y tasa de captura.
        Ejemplo: "Bulbasaur — Hábitat: grassland | Tasa de captura: 45 | Descripción: ..."
    """
    url = f"{POKEAPI_BASE}/pokemon-species/{name.lower().strip()}"
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 404:
            return f"No se encontró la especie '{name}'."
        r.raise_for_status()
        data = r.json()

        habitat = data.get("habitat") or {}
        habitat_name = habitat.get("name", "desconocido") if habitat else "desconocido"
        capture_rate = data.get("capture_rate", "N/A")

        # Buscar descripción en español, si no en inglés
        flavor_entries = data.get("flavor_text_entries", [])
        description = next(
            (e["flavor_text"] for e in flavor_entries if e["language"]["name"] == "es"),
            next(
                (e["flavor_text"] for e in flavor_entries if e["language"]["name"] == "en"),
                "Sin descripción disponible."
            )
        )
        description = description.replace("\n", " ").replace("\f", " ")

        return (
            f"{name.capitalize()} — "
            f"Hábitat: {habitat_name} | "
            f"Tasa de captura: {capture_rate} | "
            f"Descripción: {description}"
        )
    except requests.exceptions.Timeout:
        return "Timeout: La PokeAPI no respondió en 10 segundos."
    except requests.exceptions.HTTPError as e:
        return f"Error al consultar PokeAPI: {e.response.status_code} - {e.response.text}"
    except requests.exceptions.RequestException as e:
        return f"Error de conexión con PokeAPI: {str(e)}"


@tool
def search_pokemon_by_type(type_name: str) -> str:
    """Busca Pokémon por tipo y retorna hasta 10 resultados.

    Args:
        type_name: Nombre del tipo en inglés (e.g. 'fire', 'water', 'electric', 'psychic').

    Returns:
        String con hasta 10 Pokémon del tipo indicado, o un mensaje de error descriptivo.
        Ejemplo: "Pokémon de tipo 'fire':\\n- charmander\\n- charizard\\n..."
    """
    url = f"{POKEAPI_BASE}/type/{type_name.lower().strip()}"
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 404:
            return f"No se encontró el tipo '{type_name}'. Tipos válidos: fire, water, grass, electric, psychic, etc."
        r.raise_for_status()
        data = r.json()

        pokemon_list = data.get("pokemon", [])
        if not pokemon_list:
            return f"No se encontraron Pokémon de tipo '{type_name}'."

        names = [p["pokemon"]["name"] for p in pokemon_list[:10]]
        lines = [f"Pokémon de tipo '{type_name}' (mostrando {len(names)}):"]
        lines += [f"- {n}" for n in names]
        return "\n".join(lines)

    except requests.exceptions.Timeout:
        return "Timeout: La PokeAPI no respondió en 10 segundos."
    except requests.exceptions.HTTPError as e:
        return f"Error al consultar PokeAPI: {e.response.status_code} - {e.response.text}"
    except requests.exceptions.RequestException as e:
        return f"Error de conexión con PokeAPI: {str(e)}"


pokemon_tools: list = [get_pokemon, get_pokemon_species, search_pokemon_by_type]
