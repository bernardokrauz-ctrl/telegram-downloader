from nomes import limpar_nome, limpar_nome_arquivo


def test_troca_caracteres_proibidos():
    assert limpar_nome('a:b?c') == "a-b-c"


def test_nome_reservado_do_windows():
    assert limpar_nome("CON") == "_CON"


def test_nome_vazio():
    assert limpar_nome("  ...  ") == "sem_nome"


def test_nome_longo_mantem_extensao():
    nome = limpar_nome_arquivo("x" * 300 + ".mp4")
    assert nome.endswith(".mp4")
    assert len(nome) <= 104
