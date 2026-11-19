"""
utils/shapes.py
Normalización de las formas que devuelve la IA para que el overlay pueda
dibujarlas con coordenadas 0-1 independientes de la resolución.
"""

from typing import Dict, Any, List, Tuple


def parse_shapes(
    result: Dict[str, Any], target_size: Tuple[int, int]
) -> List[Dict[str, Any]]:
    """Devuelve una lista de formas normalizadas (x/y entre 0 y 1)."""
    shapes: List[Dict[str, Any]] = []

    for item in result.get("dibujar") or []:
        if not isinstance(item, dict):
            continue
        shape = dict(item)
        shape.setdefault("tipo", "circulo")
        try:
            shape["duracion"] = float(shape.get("duracion", 2.5))
        except (TypeError, ValueError):
            shape["duracion"] = 2.5
        shapes.append(shape)

    # Compatibilidad con el formato viejo {"marcar": {x, y, label, duracion}}
    marker = result.get("marcar")
    if not shapes and isinstance(marker, dict):
        tw, th = target_size
        try:
            x = float(marker.get("x", 0))
            y = float(marker.get("y", 0))
        except (TypeError, ValueError):
            return shapes

        # Si parece venir en píxeles, lo pasamos a normalizado
        if x > 1.5 or y > 1.5:
            x = x / tw if tw else 0.0
            y = y / th if th else 0.0

        try:
            duration = float(marker.get("duracion", 2.5))
        except (TypeError, ValueError):
            duration = 2.5

        shapes.append(
            {
                "tipo": "circulo",
                "x": x,
                "y": y,
                "r": 0.025,
                "label": marker.get("label", ""),
                "duracion": duration,
            }
        )

    return shapes
