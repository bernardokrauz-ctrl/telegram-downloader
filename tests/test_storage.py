import config
import storage


def test_job_rodando_volta_interrompido(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "JOBS_PATH", tmp_path / "jobs.json")
    storage.jobs.clear()
    storage.jobs["1"] = {"status": "running", "files": [{"status": "downloading"}]}
    storage.salvar_jobs()

    storage.carregar_jobs()

    assert storage.jobs["1"]["status"] == "interrupted"


def test_arquivo_apagado_nao_conta_como_baixado(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "t.db")
    arquivo = tmp_path / "a.bin"
    arquivo.write_bytes(b"1")
    storage.registrar(1, 2, arquivo)
    assert storage.caminho_baixado(1, 2) == arquivo

    arquivo.unlink()

    assert storage.caminho_baixado(1, 2) is None
