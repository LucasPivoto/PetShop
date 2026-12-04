"""Camada de dados sobre MongoDB: coleções, índices, ids, senhas e configuração."""
from datetime import datetime

import pytest

from app import create_app
from conftest import config_de_teste
from models import (
    BCRYPT_CUSTO, PERFIL_CLIENTE, TIPO_LOJA, Agendamento, EmailDuplicadoError,
    ItemAgendamento, Notificacao, Pet, Servico, Usuario, db,
)

COLECOES = {"usuarios", "pets", "servicos", "bairros_cobertura", "unidades_moveis",
            "postos_fixos", "agendamentos", "notificacoes"}


def test_colecoes_do_dominio(app, dados):
    Agendamento(cliente_id=dados.cliente, pet_id=dados.thor, data_hora=datetime(2026, 3, 3, 10),
                tipo_atendimento=TIPO_LOJA, forma_pagamento="PIX").salvar()
    Notificacao(usuario_id=dados.cliente, mensagem="oi").salvar()
    assert COLECOES <= set(db.banco.list_collection_names())


def test_email_tem_indice_unico(app):
    indices = db["usuarios"].index_information()
    assert any(info.get("unique") and info["key"] == [("email", 1)]
               for info in indices.values())


def test_ids_sao_inteiros_sequenciais_por_colecao(app):
    a = Servico(nome_servico="A", descricao="a", preco_base=1.0, duracao_minutos=10).salvar()
    b = Servico(nome_servico="B", descricao="b", preco_base=1.0, duracao_minutos=10).salvar()
    p = Pet(cliente_id=1, nome="X", especie="Cão", porte="Pequeno").salvar()
    assert (a.id, b.id, p.id) == (1, 2, 1)
    assert db["servicos"].find_one({"_id": 2})["nome_servico"] == "B"


def test_buscar_ignora_id_que_nao_e_inteiro(app, dados):
    assert Pet.buscar(str(dados.thor)) is None
    assert Pet.buscar(None) is None
    assert Pet.buscar(True) is None
    assert Pet.buscar(9999) is None


def test_senha_usa_bcrypt_com_custo_minimo_10(app):
    u = Usuario(nome="A", email="a@a.com", perfil=PERFIL_CLIENTE)
    u.set_senha("123456")
    assert u.senha_hash.startswith(f"$2b${BCRYPT_CUSTO:02d}$")
    assert BCRYPT_CUSTO >= 10
    assert u.check_senha("123456")
    assert not u.check_senha("errada")


def test_senha_vazia_ou_hash_invalido_nao_autentica(app):
    assert not Usuario(nome="A", email="a@a.com").check_senha("123456")
    assert not Usuario(nome="A", email="a@a.com", senha_hash="lixo").check_senha("123456")


def test_email_unico(app, dados):
    repetido = Usuario(nome="Outro", email="cliente@teste.com", perfil=PERFIL_CLIENTE)
    repetido.set_senha("123456")
    with pytest.raises(EmailDuplicadoError):
        repetido.salvar()
    assert repetido.id is None
    assert Usuario.contar() == 3


def test_salvar_atualiza_sem_duplicar(app, dados):
    thor = Pet.buscar(dados.thor)
    thor.porte = "Medio"
    thor.salvar()
    assert Pet.contar() == 2
    assert Pet.buscar(dados.thor).porte == "Medio"


def test_recarregar_descarta_alteracao_nao_salva(app, dados):
    thor = Pet.buscar(dados.thor)
    thor.nome = "Outro"
    thor.recarregar()
    assert thor.nome == "Thor"


def test_agendamento_guarda_itens_com_copia_do_servico(app, dados):
    ag = Agendamento(cliente_id=dados.cliente, pet_id=dados.thor,
                     data_hora=datetime(2026, 3, 3, 10), tipo_atendimento=TIPO_LOJA,
                     forma_pagamento="PIX")
    ag.itens.append(ItemAgendamento(servico_id=dados.banho, preco_aplicado=75.0))
    ag.salvar()

    banho = Servico.buscar(dados.banho)
    banho.nome_servico = "Banho Renomeado"
    banho.salvar()

    salvo = Agendamento.buscar(ag.id)
    item = salvo.itens[0]
    assert (item.nome_servico, item.preco_aplicado, item.duracao_minutos) == (
        "Banho Completo", 75.0, 45)
    assert salvo.duracao_total == 45
    assert salvo.data_hora == datetime(2026, 3, 3, 10)
    assert salvo.pet.nome == "Thor" and salvo.cliente.nome == "Carlos Cliente"


def test_relacoes(app, dados):
    cliente = Usuario.buscar(dados.cliente)
    assert [p.nome for p in cliente.pets] == ["Thor"]
    assert Pet.buscar(dados.thor).cliente.email == "cliente@teste.com"


# --- Configuração da conexão -----------------------------------------------

def test_uri_vem_da_variavel_de_ambiente(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongomock://localhost")
    monkeypatch.setenv("MONGODB_DB", "petcare_teste_env")
    aplicacao = create_app({"TESTING": True, "SEED_ON_START": False})
    assert aplicacao.config["MONGODB_URI"] == "mongomock://localhost"
    assert aplicacao.config["MONGODB_DB"] == "petcare_teste_env"
    assert db.banco.name == "petcare_teste_env"
    db.apagar_tudo()


def test_sem_uri_usa_banco_em_memoria_e_avisa(monkeypatch, capsys):
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("MONGODB_DB", raising=False)
    aplicacao = create_app({"TESTING": True, "SEED_ON_START": False, "MONGODB_URI": None})
    assert db.em_memoria is True
    assert aplicacao.config["MONGODB_DB"] == "petcare"
    assert "MONGODB_URI" in capsys.readouterr().out
    db.apagar_tudo()


def test_banco_em_memoria_persiste_entre_apps_do_mesmo_processo():
    config = config_de_teste(MONGODB_URI="mongomock://localhost")
    with create_app(config).app_context():
        Servico(nome_servico="A", descricao="a", preco_base=1.0, duracao_minutos=10).salvar()
    with create_app(config).app_context():
        assert Servico.contar() == 1
    db.apagar_tudo()


def test_servidor_inacessivel_falha_com_mensagem_clara():
    config = config_de_teste(MONGODB_URI="mongodb://127.0.0.1:1/?serverSelectionTimeoutMS=300")
    with pytest.raises(RuntimeError, match="MongoDB"):
        create_app(config)


def test_uri_ainda_com_marcadores_do_modelo_explica_o_que_trocar():
    # Quem copia o .env.example sem colar a string do Atlas recebe a dica certa,
    # não um traceback de DNS do driver.
    uri = "mongodb+srv://<usuario>:<senha>@<cluster>.mongodb.net/?retryWrites=true"
    with pytest.raises(RuntimeError, match="<senha>"):
        create_app(config_de_teste(MONGODB_URI=uri))


def test_uri_mal_formada_falha_com_mensagem_clara():
    # O driver recusa a string já ao criar o cliente (InvalidURI / ConfigurationError).
    with pytest.raises(RuntimeError, match="MONGODB_URI"):
        create_app(config_de_teste(MONGODB_URI="mongodb://localhost:porta"))
