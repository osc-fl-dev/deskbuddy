"""Tests del parser de formas que devuelve la IA."""

from utils.shapes import parse_shapes


def test_parse_draw_shapes_normalized():
    result = {
        "hablar": True,
        "mensaje": "hola",
        "dibujar": [
            {"tipo": "circulo", "x": 0.5, "y": 0.4},
            {"tipo": "rect", "x": 0.1, "y": 0.2, "w": 0.3, "h": 0.1, "duracion": "3"},
        ],
    }
    shapes = parse_shapes(result, (1024, 768))
    assert len(shapes) == 2
    assert shapes[0]["tipo"] == "circulo"
    assert shapes[0]["duracion"] == 2.5
    assert shapes[1]["duracion"] == 3.0


def test_parse_legacy_marker_pixels():
    result = {"marcar": {"x": 512, "y": 384, "label": "esto", "duracion": 2}}
    shapes = parse_shapes(result, (1024, 768))
    assert len(shapes) == 1
    assert shapes[0]["x"] == 0.5
    assert shapes[0]["y"] == 0.5
    assert shapes[0]["label"] == "esto"


def test_parse_legacy_marker_normalized():
    result = {"marcar": {"x": 0.25, "y": 0.75}}
    shapes = parse_shapes(result, (1024, 768))
    assert shapes[0]["x"] == 0.25
    assert shapes[0]["y"] == 0.75


def test_parse_ignores_bad_items():
    result = {"dibujar": [None, "nope", {"tipo": "circulo", "x": 0.1, "y": 0.1}]}
    shapes = parse_shapes(result, (800, 600))
    assert len(shapes) == 1


def test_parse_empty():
    assert parse_shapes({}, (800, 600)) == []
