"""Tests de la memoria de sesión persistente."""

import utils.memory as memory


def test_save_and_load_roundtrip(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(memory, "MEMORY_PATH", str(path))

    memory.save_memory({"context": [{"role": "assistant", "content": "hola"}]})
    loaded = memory.load_memory()

    assert loaded["context"] == [{"role": "assistant", "content": "hola"}]


def test_load_missing_file_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "nope.json"))
    assert memory.load_memory() == {"context": []}


def test_load_corrupt_file_returns_empty(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    path.write_text("no es json", encoding="utf-8")
    monkeypatch.setattr(memory, "MEMORY_PATH", str(path))

    assert memory.load_memory() == {"context": []}


def test_save_caps_messages(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(memory, "MEMORY_PATH", str(path))

    context = [{"role": "assistant", "content": str(i)} for i in range(50)]
    memory.save_memory({"context": context})

    loaded = memory.load_memory()
    assert len(loaded["context"]) == memory.MAX_MESSAGES


def test_clear_memory(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(memory, "MEMORY_PATH", str(path))
    memory.save_memory({"context": [{"role": "user", "content": "x"}]})

    memory.clear_memory()

    assert not path.exists()
    assert memory.load_memory() == {"context": []}


def test_suggest_tone_empty_history(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "memory.json"))
    assert memory.suggest_tone() == ""


def test_suggest_tone_detects_voseo_and_brief(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(memory, "MEMORY_PATH", str(path))
    memory.save_memory(
        {
            "context": [
                {"role": "user", "content": "decime si podés ver esto"},
                {"role": "assistant", "content": "sí"},
            ]
        }
    )

    tone = memory.suggest_tone()

    assert "voseo" in tone
    assert "breve" in tone


def test_suggest_tone_detects_formal(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(memory, "MEMORY_PATH", str(path))
    memory.save_memory(
        {
            "context": [
                {
                    "role": "user",
                    "content": "Estimado, le agradezco si sería posible ayudarme con esta consulta detallada.",
                },
            ]
        }
    )

    tone = memory.suggest_tone()

    assert "formal" in tone
