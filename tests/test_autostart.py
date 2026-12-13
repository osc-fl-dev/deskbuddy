"""Tests del arranque automático con el registro de Windows (con winreg falso)."""

import sys
import types

import utils.autostart as autostart


class _FakeKey:
    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def _install_fake_winreg(monkeypatch, *, value="", missing=False):
    calls = {}
    module = types.ModuleType("winreg")
    module.HKEY_CURRENT_USER = object()
    module.KEY_SET_VALUE = 1
    module.REG_SZ = 1

    def open_key(*args):
        calls["open"] = args
        if missing:
            raise FileNotFoundError
        return _FakeKey()

    def create_key(*args):
        calls["create"] = args
        return _FakeKey()

    def query_value_ex(_key, name):
        calls["query"] = name
        if missing:
            raise FileNotFoundError
        return value, module.REG_SZ

    def set_value_ex(*args):
        calls["set"] = args

    def delete_value(*args):
        calls["delete"] = args

    module.OpenKey = open_key
    module.CreateKey = create_key
    module.QueryValueEx = query_value_ex
    module.SetValueEx = set_value_ex
    module.DeleteValue = delete_value
    monkeypatch.setitem(sys.modules, "winreg", module)
    return calls


def test_is_enabled_true(monkeypatch):
    monkeypatch.setattr(autostart, "_is_windows", lambda: True)
    monkeypatch.setattr(autostart, "_command", lambda: "comando")
    calls = _install_fake_winreg(monkeypatch, value="comando")

    assert autostart.is_enabled() is True
    assert calls["query"] == autostart.APP_NAME


def test_is_enabled_false_when_missing(monkeypatch):
    monkeypatch.setattr(autostart, "_is_windows", lambda: True)
    _install_fake_winreg(monkeypatch, missing=True)

    assert autostart.is_enabled() is False


def test_enable_writes_command(monkeypatch):
    monkeypatch.setattr(autostart, "_is_windows", lambda: True)
    monkeypatch.setattr(autostart, "_command", lambda: "comando")
    calls = _install_fake_winreg(monkeypatch)

    assert autostart.enable() is True
    assert calls["set"][1] == autostart.APP_NAME
    assert calls["set"][4] == "comando"


def test_disable_deletes_value(monkeypatch):
    monkeypatch.setattr(autostart, "_is_windows", lambda: True)
    calls = _install_fake_winreg(monkeypatch)

    assert autostart.disable() is True
    assert calls["delete"][1] == autostart.APP_NAME


def test_non_windows_is_noop(monkeypatch):
    monkeypatch.setattr(autostart, "_is_windows", lambda: False)

    assert autostart.is_enabled() is False
    assert autostart.enable() is False
    assert autostart.disable() is False
    assert autostart.set_enabled(True) is False
    assert autostart.set_enabled(False) is False


def test_set_enabled_delegates(monkeypatch):
    monkeypatch.setattr(autostart, "enable", lambda: True)
    monkeypatch.setattr(autostart, "disable", lambda: False)

    assert autostart.set_enabled(True) is True
    assert autostart.set_enabled(False) is False


def test_command_uses_pythonw_in_development(monkeypatch, tmp_path):
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    python = scripts / "python.exe"
    python.write_bytes(b"")
    pythonw = scripts / "pythonw.exe"
    pythonw.write_bytes(b"")
    monkeypatch.setattr(sys, "executable", str(python))
    monkeypatch.delattr(sys, "frozen", raising=False)

    command = autostart._command()

    assert str(pythonw) in command
    assert "main.py" in command


def test_command_falls_back_to_python(monkeypatch, tmp_path):
    python = tmp_path / "python.exe"
    python.write_bytes(b"")
    monkeypatch.setattr(sys, "executable", str(python))
    monkeypatch.delattr(sys, "frozen", raising=False)

    command = autostart._command()

    assert str(python) in command
    assert "main.py" in command


def test_command_frozen_uses_executable(monkeypatch, tmp_path):
    exe = tmp_path / "DeskBuddy.exe"
    exe.write_bytes(b"")
    monkeypatch.setattr(sys, "executable", str(exe))
    monkeypatch.setattr(sys, "frozen", True, raising=False)

    assert autostart._command() == f'"{exe}"'
