"""Fixtures dos testes.

Por padrão os testes usam um MongoDB em memória (mongomock), sem servidor.
Para rodá-los contra um MongoDB de verdade (local ou Atlas), defina
TEST_MONGODB_URI; cada teste usa um banco próprio, apagado ao final.
"""
import os
import uuid
from datetime import date, datetime
from types import SimpleNamespace

import bcrypt
import pytest
from pymongo.errors import PyMongoError

from app import create_app
from models import (
    PERFIL_CLIENTE, PERFIL_PRESTADOR, URI_MEMORIA, BairroCobertura, Pet, PostoFixo,
    Servico, UnidadeMovel, Usuario, db,
)

# Relógio fixo para os testes das regras de negócio.
AGORA = datetime(2026, 3, 2, 7, 0)
DIA = date(2026, 3, 3)

# O BCrypt é lento de propósito; o hash é calculado uma vez para toda a suíte.
_HASH_123456 = bcrypt.hashpw(b"123456", bcrypt.gensalt(4)).decode("ascii")

URI_TESTES = os.environ.get("TEST_MONGODB_URI") or URI_MEMORIA


def config_de_teste(**extra) -> dict:
    """Configuração de um app de teste com banco novo e exclusivo."""
    return {
        "TESTING": True,
        "MONGODB_URI": URI_TESTES,
        "MONGODB_DB": f"petcare_teste_{uuid.uuid4().hex[:12]}",
        "SEED_ON_START": False,
        "CSRF_ENABLED": False,
        **extra,
    }


@pytest.fixture(autouse=True)
def _apagar_banco_de_teste():
    """Apaga, ao fim de cada teste, o banco de teste que ele tiver usado."""
    yield
    if db.banco is not None and db.banco.name.startswith("petcare_teste_"):
        try:
            db.apagar_tudo()
        except PyMongoError:
            pass  # servidor inacessível de propósito (teste de falha de conexão)


@pytest.fixture
def app():
    aplicacao = create_app(config_de_teste())
    with aplicacao.app_context():
        yield aplicacao


@pytest.fixture
def client(app):
    return app.test_client()


def _usuario(nome, email, perfil, bairro=None, endereco=None):
    return Usuario(nome=nome, email=email, perfil=perfil, telefone="(35) 99999-0000",
                   bairro=bairro, endereco_completo=endereco,
                   senha_hash=_HASH_123456).salvar()


@pytest.fixture
def dados(app):
    cliente = _usuario("Carlos Cliente", "cliente@teste.com", PERFIL_CLIENTE,
                       "BPS", "Rua Coronel Rennó, 120")
    maria = _usuario("Maria Souza", "maria@teste.com", PERFIL_CLIENTE,
                     "Centro", "Praça Theodomiro Santiago, 45")
    prestador = _usuario("Equipe PetMóvel", "admin@petmovel.com", PERFIL_PRESTADOR)

    thor = Pet(cliente_id=cliente.id, nome="Thor", especie="Cão", porte="Grande",
               restricoes_medicas="Alergia a shampoo perfumado").salvar()
    luna = Pet(cliente_id=maria.id, nome="Luna", especie="Gato", porte="Pequeno").salvar()
    banho = Servico(nome_servico="Banho Completo", descricao="Banho", preco_base=50.0,
                    duracao_minutos=45).salvar()
    unhas = Servico(nome_servico="Corte de Unhas", descricao="Unhas", preco_base=20.0,
                    duracao_minutos=15).salvar()
    centro = BairroCobertura(nome_bairro="Centro", ativo=True).salvar()
    bps = BairroCobertura(nome_bairro="BPS", ativo=True).salvar()
    cruzeiro = BairroCobertura(nome_bairro="Cruzeiro", ativo=False).salvar()
    van = UnidadeMovel(modelo="Van PetMóvel 01", placa="ABC-1D23",
                       profissional_responsavel="João Ferreira", ativo=True).salvar()
    baia1 = PostoFixo(identificacao_mesa="Baia 01 - Loja Física",
                      responsavel_setor="Ana Lima", ativo=True).salvar()
    baia2 = PostoFixo(identificacao_mesa="Baia 02 - Loja Física",
                      responsavel_setor="Pedro Santos", ativo=True).salvar()

    return SimpleNamespace(
        cliente=cliente.id, maria=maria.id, prestador=prestador.id,
        thor=thor.id, luna=luna.id, banho=banho.id, unhas=unhas.id,
        centro=centro.id, bps=bps.id, cruzeiro=cruzeiro.id,
        van=van.id, baia1=baia1.id, baia2=baia2.id,
    )


def login(client, email, senha="123456"):
    return client.post("/login", data={"email": email, "senha": senha})
