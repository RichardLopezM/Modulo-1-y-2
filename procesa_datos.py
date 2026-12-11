import json
from collections import defaultdict
from pathlib import Path
from typing import Any


class ErrorEstructuraJSON(Exception):
    """Excepción personalizada cuando el JSON es válido pero no tiene la estructura esperada."""  # noqa: E501


def cargar_json(ruta_archivo: Path) -> list[dict[str, Any]]:
    """Lee un archivo JSON y valida que su raíz sea una lista de objetos."""
    try:
        contenido = ruta_archivo.read_text(encoding="utf-8")
        datos = json.loads(contenido)
    except FileNotFoundError as err:
        raise FileNotFoundError(f"No se encontró el archivo: '{ruta_archivo}'") from err
    except PermissionError as err:
        raise PermissionError(f"Sin permisos de lectura : '{ruta_archivo}'") from err
    except UnicodeDecodeError as err:
        raise ValueError(
            f"El archivo '{ruta_archivo}' no tiene una codificación UTF-8 válida."
        ) from err
    except json.JSONDecodeError as err:
        raise ValueError(
            f"Formato JSON inválido en '{ruta_archivo}' "
            f"(línea {err.lineno}, columna {err.colno}): {err.msg}"
        ) from err

    if not isinstance(datos, list):
        raise ErrorEstructuraJSON(
            f"Se espera una lista en la raíz JSON, se recibió: {type(datos).__name__}"
        )

    return datos


def filtrar_y_agregar(
    registros: list[dict[str, Any]],
    estado_requerido: str = "completado",
    monto_minimo: float = 0.0,
) -> dict[str, Any]:
    """Filtra registros válidos y calcula métricas agregadas y por categoría."""
    filtrados: list[dict[str, Any]] = []
    omitidos = 0
    totales_por_categoria: defaultdict[str, float] = defaultdict(float)

    for indice, item in enumerate(registros, start=1):
        if not isinstance(item, dict):
            omitidos += 1
            continue

        # Validación segura de campos y tipos esperados
        estado = item.get("estado")
        categoria = item.get("categoria")
        monto = item.get("monto")

        if (
            not isinstance(estado, str)
            or not isinstance(categoria, str)
            or not isinstance(monto, (int, float))
            or isinstance(monto, bool)  # Evita que True/False pasen como int
        ):
            print(f"[Advertencia] Registro #{indice} omitido tipos/campos inválidos.")
            omitidos += 1
            continue

        # Aplicar filtros
        if estado == estado_requerido and monto >= monto_minimo:
            filtrados.append(item)
            totales_por_categoria[categoria] += float(monto)

    total_general = sum(totales_por_categoria.values())
    cantidad = len(filtrados)
    promedio = total_general / cantidad if cantidad > 0 else 0.0

    return {
        "total_registros_leidos": len(registros),
        "registros_omitidos": omitidos,
        "registros_filtrados": cantidad,
        "total_monto": round(total_general, 2),
        "promedio_monto": round(promedio, 2),
        "por_categoria": {
            cat: round(subtotal, 2) for cat, subtotal in totales_por_categoria.items()
        },
    }


def main() -> None:
    ruta = Path("datos.json")

    try:
        registros = cargar_json(ruta)
        resumen = filtrar_y_agregar(
            registros,
            estado_requerido="completado",
            monto_minimo=200.0,
        )
    except (FileNotFoundError, PermissionError, ValueError,
            ErrorEstructuraJSON) as error:
        print(f"[Error] {error}")
        return
    except OSError as error:
        print(f"[Error del sistema] No se pudo acceder al archivo: {error}")
        return

    print("Procesamiento exitoso:")
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()  # noqa: W292