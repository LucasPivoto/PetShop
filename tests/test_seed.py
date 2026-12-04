from datetime import date, datetime

import seed
from app import create_app
from models import (
    CONCLUIDO, CONFIRMADO, EM_ATENDIMENTO, PENDENTE, PERFIL_CLIENTE,
    PERFIL_PRESTADOR, Agendamento, BairroCobertura, Notificacao, Pet, PostoFixo,
    Servico, UnidadeMovel, Usuario, db,
)
from conftest import config_de_teste
from services import calcular_total


def test_seed_contagens(app):
    seed.popular()
    assert Usuario.contar() == 3
    assert Pet.contar() == 3
    assert Servico.contar() == 5
    assert BairroCobertura.contar() == 6
    assert UnidadeMovel.contar() == 1
    assert PostoFixo.contar() == 2
    assert Agendamento.contar() == 4
    assert {a.status for a in Agendamento.listar()} == {
        PENDENTE, CONFIRMADO, EM_ATENDIMENTO, CONCLUIDO}


def test_seed_credenciais(app):
    seed.popular()
    esperado = {
        "admin@petmovel.com": (PERFIL_PRESTADOR, None),
        "cliente@teste.com": (PERFIL_CLIENTE, "BPS"),
        "maria@teste.com": (PERFIL_CLIENTE, "Centro"),
    }
    for email, (perfil, bairro) in esperado.items():
        u = Usuario.unico(dict(email=email))
        assert u.check_senha("123456")
        assert u.perfil == perfil
        assert u.bairro == bairro
    assert "Itajubá" in Usuario.unico(dict(email="cliente@teste.com")).endereco_completo


def test_seed_pets(app):
    seed.popular()
    pets = {(p.nome, p.especie, p.porte, p.restricoes_medicas) for p in Pet.listar()}
    assert pets == {
        ("Thor", "Cão", "Grande", "Alergia a shampoo perfumado"),
        ("Luna", "Gato", "Pequeno", None),
        ("Bob", "Cão", "Medio", None),
    }


def test_seed_servicos(app):
    seed.popular()
    servicos = {(s.nome_servico, s.preco_base, s.duracao_minutos) for s in Servico.listar()}
    assert servicos == {
        ("Banho Completo", 50.0, 45), ("Tosa Higiênica", 35.0, 30),
        ("Tosa Completa", 70.0, 60), ("Corte de Unhas", 20.0, 15),
        ("Hidratação de Pelos", 40.0, 30),
    }
    assert all(s.descricao for s in Servico.listar())


def test_seed_cruzeiro_inativo(app):
    seed.popular()
    ativos = {b.nome_bairro for b in BairroCobertura.listar(dict(ativo=True))}
    inativos = {b.nome_bairro for b in BairroCobertura.listar(dict(ativo=False))}
    assert ativos == {"Centro", "BPS", "Pinheirinho", "Varginha", "Morro Chic"}
    assert inativos == {"Cruzeiro"}


def test_seed_recursos(app):
    seed.popular()
    van = UnidadeMovel.unico()
    assert (van.modelo, van.placa, van.ativo) == ("Van PetMóvel 01", "ABC-1D23", True)
    assert {p.identificacao_mesa for p in PostoFixo.listar()} == {
        "Baia 01 - Loja Física", "Baia 02 - Loja Física"}


def test_seed_totais_coerentes(app):
    seed.popular()
    totais = set()
    for ag in Agendamento.listar():
        soma = round(sum(i.preco_aplicado for i in ag.itens), 2)
        assert ag.valor_total == soma
        assert ag.valor_total == calcular_total([i.servico for i in ag.itens], ag.pet.porte)
        assert ag.cliente_id == ag.pet.cliente_id
        totais.add((ag.status, ag.valor_total))
    assert totais == {(PENDENTE, 105.0), (CONFIRMADO, 43.75),
                      (EM_ATENDIMENTO, 90.0), (CONCLUIDO, 105.0)}


def test_seed_recursos_alocados(app):
    seed.popular()
    por_status = {a.status: a for a in Agendamento.listar()}
    assert por_status[PENDENTE].unidade_movel_id is None
    assert por_status[PENDENTE].posto_fixo_id is None
    assert por_status[CONFIRMADO].posto_fixo_id is not None
    assert por_status[EM_ATENDIMENTO].unidade_movel_id is not None
    assert por_status[CONCLUIDO].posto_fixo_id is not None
    assert por_status[PENDENTE].bairro_atendimento == "BPS"
    assert por_status[EM_ATENDIMENTO].bairro_atendimento == "Centro"


def test_seed_datas_relativas(app):
    seed.popular(agora=datetime(2026, 3, 2, 9, 0))
    dias = sorted(a.data_hora.date() for a in Agendamento.listar())
    assert dias == [date(2026, 3, 1)] + [date(2026, 3, 2)] * 3


def test_seed_notificacoes(app):
    seed.popular()
    assert Notificacao.contar() == 4
    assert Notificacao.contar(dict(lida=False)) == 4
    for ag in Agendamento.listar():
        assert any(ag.status in n.mensagem
                   for n in Notificacao.listar({"usuario_id": ag.cliente_id}))


def test_popular_se_vazio_idempotente(app):
    assert seed.popular_se_vazio() is True
    assert seed.popular_se_vazio() is False
    assert Usuario.contar() == 3
    assert Agendamento.contar() == 4


def test_create_app_popula():
    config = config_de_teste(SEED_ON_START=True)
    with create_app(config).app_context():
        assert Usuario.contar() == 3
        assert Agendamento.contar() == 4
    # Reiniciar com o mesmo banco não duplica nada.
    with create_app(config).app_context():
        assert Usuario.contar() == 3
        assert Agendamento.contar() == 4
    db.apagar_tudo()


def test_seed_usa_bcrypt(app):
    seed.popular()
    assert all(u.senha_hash.startswith("$2b$") for u in Usuario.listar())


def test_resetar_funciona_sem_permissao_de_dropdatabase(app, monkeypatch):
    # No Atlas, o usuário do projeto tem só readWrite no banco, que permite apagar
    # coleções mas não o banco inteiro (dropDatabase).
    from pymongo.errors import OperationFailure

    def sem_permissao(*_args, **_kwargs):
        raise OperationFailure("not authorized on petcare to execute command "
                               "{ dropDatabase: 1 }", code=13)

    seed.popular()
    Servico(nome_servico="Extra", descricao="x", preco_base=1.0, duracao_minutos=5).salvar()
    monkeypatch.setattr(db.cliente, "drop_database", sem_permissao)
    seed.resetar()
    assert Usuario.contar() == 3
    assert Agendamento.contar() == 4
    assert Servico.contar() == 5
