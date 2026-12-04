"""Camada de dados do Pet Care / PetMóvel Itajubá sobre MongoDB.

Usa o driver oficial PyMongo. Cada entidade é uma classe Python pequena,
gravada como um documento na sua coleção:

    usuarios, pets, servicos, bairros_cobertura, unidades_moveis,
    postos_fixos, agendamentos (com os serviços embutidos) e notificacoes.

Os identificadores são inteiros sequenciais (coleção `contadores`), para que
as URLs e as telas continuem mostrando "Agendamento #5" em vez de um ObjectId.
"""
from __future__ import annotations

import os
from datetime import datetime

import bcrypt
from pymongo import ASCENDING, DESCENDING, ReturnDocument

# --- Constantes de domínio -------------------------------------------------

PERFIL_CLIENTE = "CLIENTE"
PERFIL_PRESTADOR = "PRESTADOR"

ESPECIES = ("Cão", "Gato")
PORTES = ("Pequeno", "Medio", "Grande")
MULTIPLICADORES = {"Pequeno": 1.0, "Medio": 1.25, "Grande": 1.5}

TIPO_LOJA = "PRESENCIAL_LOJA"
TIPO_MOVEL = "DOMICILIO_MOVEL"
TIPOS = (TIPO_LOJA, TIPO_MOVEL)

FORMAS_PAGAMENTO = ("Dinheiro", "Cartao", "PIX")

PENDENTE = "Pendente"
CONFIRMADO = "Confirmado"
EM_DESLOCAMENTO = "Em Deslocamento"
EM_ATENDIMENTO = "Em Atendimento"
CONCLUIDO = "Concluído"
CANCELADO = "Cancelado"

STATUS_ATIVOS = (PENDENTE, CONFIRMADO, EM_DESLOCAMENTO, EM_ATENDIMENTO)
STATUS_FINAIS = (CONCLUIDO, CANCELADO)

# Slots de atendimento: horas cheias das 08:00 às 17:00.
HORAS_ATENDIMENTO = range(8, 18)

# Custo do BCrypt (RNF02 exige ao menos 10).
BCRYPT_CUSTO = 12

URI_MEMORIA = "mongomock://localhost"


# --- Conexão ---------------------------------------------------------------

class EmailDuplicadoError(Exception):
    """O e-mail já pertence a outra conta (índice único de `usuarios`)."""


class Banco:
    """Conexão com o MongoDB, configurada uma vez pela fábrica do app."""

    _cliente_memoria = None

    def __init__(self):
        self.cliente = None
        self.banco = None
        self.em_memoria = False

    def conectar(self, uri: str | None, nome: str = "petcare") -> None:
        uri = (uri or "").strip() or URI_MEMORIA
        self.em_memoria = uri.startswith("mongomock://")
        if self.em_memoria:
            import mongomock
            # Um único cliente por processo: os dados sobrevivem a um novo create_app().
            if Banco._cliente_memoria is None:
                Banco._cliente_memoria = mongomock.MongoClient()
            self.cliente = Banco._cliente_memoria
        else:
            from pymongo import MongoClient
            opcoes = {"appname": "petcare"}
            if "serverselectiontimeoutms" not in uri.lower():
                opcoes["serverSelectionTimeoutMS"] = 10_000
            if uri.startswith("mongodb+srv://") or "tls=true" in uri.lower():
                import certifi  # cadeia de certificados para o TLS do Atlas (Windows incluso)
                opcoes["tlsCAFile"] = certifi.where()
            self.cliente = MongoClient(uri, **opcoes)
        self.banco = self.cliente[nome]

    def verificar(self) -> None:
        """Falha cedo, com o erro do driver, se o servidor não responde."""
        self.banco.command("ping")

    def criar_indices(self) -> None:
        b = self.banco
        b.usuarios.create_index("email", unique=True)
        b.pets.create_index("cliente_id")
        b.agendamentos.create_index([("tipo_atendimento", ASCENDING),
                                     ("data_hora", ASCENDING), ("status", ASCENDING)])
        b.agendamentos.create_index([("cliente_id", ASCENDING), ("data_hora", DESCENDING)])
        b.notificacoes.create_index([("usuario_id", ASCENDING), ("lida", ASCENDING)])

    def __getitem__(self, colecao: str):
        if self.banco is None:
            raise RuntimeError("Banco não conectado: use create_app() primeiro.")
        return self.banco[colecao]

    def proximo_id(self, colecao: str) -> int:
        contador = self["contadores"].find_one_and_update(
            {"_id": colecao}, {"$inc": {"seq": 1}}, upsert=True,
            return_document=ReturnDocument.AFTER)
        return contador["seq"]

    def apagar_tudo(self) -> None:
        """Apaga todas as coleções do banco, uma a uma.

        Não usa dropDatabase: o usuário do projeto no Atlas tem o papel readWrite,
        que permite apagar coleções, mas não o banco inteiro.
        """
        for nome in self.banco.list_collection_names():
            if not nome.startswith("system."):
                self.banco.drop_collection(nome)

    def fechar(self) -> None:
        if self.cliente is not None and not self.em_memoria:
            self.cliente.close()


db = Banco()


def uri_configurada() -> str | None:
    """MONGODB_URI do ambiente (ou do arquivo .env, carregado por app.py)."""
    return os.environ.get("MONGODB_URI") or None


# --- Base dos documentos ---------------------------------------------------

class Documento:
    """Entidade gravada como documento: atributos simples + id inteiro."""

    colecao: str = ""
    campos: tuple[str, ...] = ()
    padroes: dict = {}

    def __init__(self, id: int | None = None, **valores):
        self.id = id
        for campo in self.campos:
            padrao = self.padroes.get(campo)
            setattr(self, campo, valores.pop(campo, padrao() if callable(padrao) else padrao))
        if valores:
            raise TypeError(f"{type(self).__name__}: campos desconhecidos {sorted(valores)}")

    def __repr__(self):
        return f"<{type(self).__name__} {self.id}>"

    def __eq__(self, outro):
        return type(outro) is type(self) and outro.id is not None and outro.id == self.id

    __hash__ = object.__hash__

    # Conversão documento <-> objeto
    def para_documento(self) -> dict:
        return {campo: getattr(self, campo) for campo in self.campos}

    @classmethod
    def de_documento(cls, doc: dict | None):
        if doc is None:
            return None
        doc = dict(doc)
        objeto = cls.__new__(cls)
        objeto.id = doc.pop("_id")
        for campo in cls.campos:
            padrao = cls.padroes.get(campo)
            setattr(objeto, campo, doc.get(campo, padrao() if callable(padrao) else padrao))
        objeto._depois_de_carregar()
        return objeto

    def _depois_de_carregar(self) -> None:
        """Gancho para converter subdocumentos em objetos."""

    # Consultas
    @classmethod
    def _col(cls):
        return db[cls.colecao]

    @classmethod
    def buscar(cls, id_):
        if not isinstance(id_, int) or isinstance(id_, bool):
            return None
        return cls.de_documento(cls._col().find_one({"_id": id_}))

    @classmethod
    def listar(cls, filtro: dict | None = None, ordem=None) -> list:
        cursor = cls._col().find(filtro or {})
        cursor = cursor.sort(ordem or [("_id", ASCENDING)])
        return [cls.de_documento(doc) for doc in cursor]

    @classmethod
    def contar(cls, filtro: dict | None = None) -> int:
        return cls._col().count_documents(filtro or {})

    @classmethod
    def primeiro(cls, filtro: dict | None = None, ordem=None):
        resultado = cls.listar(filtro, ordem)
        return resultado[0] if resultado else None

    @classmethod
    def unico(cls, filtro: dict | None = None):
        resultado = cls.listar(filtro)
        if len(resultado) != 1:
            raise LookupError(f"{cls.__name__}: esperado 1 documento, há {len(resultado)}")
        return resultado[0]

    # Escrita
    def salvar(self):
        dados = self.para_documento()
        if self.id is None:
            self.id = db.proximo_id(self.colecao)
            self._col().insert_one({"_id": self.id, **dados})
        else:
            self._col().replace_one({"_id": self.id}, dados, upsert=True)
        return self

    def excluir(self) -> None:
        self._col().delete_one({"_id": self.id})

    def recarregar(self):
        """Relê o documento do banco (descarta alterações não salvas)."""
        novo = type(self).buscar(self.id)
        if novo is not None:
            self.__dict__.clear()
            self.__dict__.update(novo.__dict__)
        return self

    def _relacionado(self, modelo, id_):
        """Documento referenciado por `id_`, lido uma vez por objeto.

        As telas consultam várias vezes o mesmo pet ou tutor de um agendamento;
        guardar a leitura evita uma ida ao banco (no Atlas, pela rede) a cada uso.
        """
        cache = self.__dict__.setdefault("_cache", {})
        chave = (modelo.colecao, id_)
        if chave not in cache:
            cache[chave] = modelo.buscar(id_) if id_ is not None else None
        return cache[chave]


# --- Coleções --------------------------------------------------------------

class Usuario(Documento):
    colecao = "usuarios"
    campos = ("nome", "email", "senha_hash", "telefone", "endereco_completo",
              "bairro", "perfil")
    padroes = {"perfil": PERFIL_CLIENTE}

    def set_senha(self, senha: str) -> None:
        self.senha_hash = bcrypt.hashpw(
            senha.encode("utf-8"), bcrypt.gensalt(BCRYPT_CUSTO)).decode("ascii")

    def check_senha(self, senha: str) -> bool:
        if not self.senha_hash:
            return False
        try:
            return bcrypt.checkpw(senha.encode("utf-8"), self.senha_hash.encode("ascii"))
        except ValueError:
            return False

    def salvar(self):
        from pymongo.errors import DuplicateKeyError
        try:
            return super().salvar()
        except DuplicateKeyError:
            if self.id is not None and not self._col().find_one({"_id": self.id}):
                self.id = None  # a inserção não aconteceu
            raise EmailDuplicadoError(self.email) from None

    @property
    def eh_prestador(self) -> bool:
        return self.perfil == PERFIL_PRESTADOR

    @property
    def pets(self) -> list[Pet]:
        return Pet.listar({"cliente_id": self.id}, [("nome", ASCENDING), ("_id", ASCENDING)])

    @classmethod
    def por_email(cls, email: str):
        return cls.de_documento(cls._col().find_one({"email": email}))


class Pet(Documento):
    colecao = "pets"
    campos = ("cliente_id", "nome", "especie", "porte", "restricoes_medicas")

    @property
    def cliente(self) -> Usuario | None:
        return self._relacionado(Usuario, self.cliente_id)

    @property
    def agendamentos(self) -> list[Agendamento]:
        return Agendamento.listar({"pet_id": self.id})


class Servico(Documento):
    colecao = "servicos"
    campos = ("nome_servico", "descricao", "preco_base", "duracao_minutos")


class BairroCobertura(Documento):
    colecao = "bairros_cobertura"
    campos = ("nome_bairro", "ativo")
    padroes = {"ativo": True}


class UnidadeMovel(Documento):
    colecao = "unidades_moveis"
    campos = ("modelo", "placa", "profissional_responsavel", "ativo")
    padroes = {"ativo": True}


class PostoFixo(Documento):
    colecao = "postos_fixos"
    campos = ("identificacao_mesa", "responsavel_setor", "ativo")
    padroes = {"ativo": True}


class ItemAgendamento:
    """Serviço dentro de um agendamento (subdocumento de `agendamentos.itens`).

    Guarda uma cópia do nome e da duração do serviço na data do agendamento, para
    o histórico não mudar se o serviço for renomeado depois.
    """

    def __init__(self, servico_id: int, preco_aplicado: float,
                 nome_servico: str | None = None, duracao_minutos: int | None = None):
        self.servico_id = servico_id
        self.preco_aplicado = preco_aplicado
        self.nome_servico = nome_servico
        self.duracao_minutos = duracao_minutos

    @classmethod
    def de_servico(cls, servico: Servico, preco_aplicado: float) -> ItemAgendamento:
        return cls(servico.id, preco_aplicado, servico.nome_servico, servico.duracao_minutos)

    @property
    def servico(self) -> Servico | None:
        return Servico.buscar(self.servico_id)

    def completar(self) -> None:
        if self.nome_servico is None or self.duracao_minutos is None:
            servico = self.servico
            if servico is not None:
                self.nome_servico = self.nome_servico or servico.nome_servico
                if self.duracao_minutos is None:
                    self.duracao_minutos = servico.duracao_minutos

    def para_documento(self) -> dict:
        self.completar()
        return {"servico_id": self.servico_id, "nome_servico": self.nome_servico,
                "preco_aplicado": self.preco_aplicado,
                "duracao_minutos": self.duracao_minutos}


class Agendamento(Documento):
    colecao = "agendamentos"
    campos = ("cliente_id", "pet_id", "data_hora", "tipo_atendimento",
              "endereco_atendimento", "bairro_atendimento", "status",
              "forma_pagamento", "valor_total", "unidade_movel_id", "posto_fixo_id",
              "itens", "criado_em")
    padroes = {"status": PENDENTE, "valor_total": 0.0, "itens": list,
               "criado_em": datetime.now}

    def _depois_de_carregar(self) -> None:
        self.itens = [ItemAgendamento(**item) for item in (self.itens or [])]

    def para_documento(self) -> dict:
        doc = super().para_documento()
        doc["itens"] = [item.para_documento() for item in self.itens]
        return doc

    @property
    def cliente(self) -> Usuario | None:
        return self._relacionado(Usuario, self.cliente_id)

    @property
    def pet(self) -> Pet | None:
        return self._relacionado(Pet, self.pet_id)

    @property
    def unidade_movel(self) -> UnidadeMovel | None:
        return self._relacionado(UnidadeMovel, self.unidade_movel_id)

    @property
    def posto_fixo(self) -> PostoFixo | None:
        return self._relacionado(PostoFixo, self.posto_fixo_id)

    @property
    def duracao_total(self) -> int:
        return sum(item.duracao_minutos or 0 for item in self.itens)

    @property
    def em_domicilio(self) -> bool:
        return self.tipo_atendimento == TIPO_MOVEL


class Notificacao(Documento):
    colecao = "notificacoes"
    campos = ("usuario_id", "mensagem", "lida", "criada_em")
    padroes = {"lida": False, "criada_em": datetime.now}

    @property
    def usuario(self) -> Usuario | None:
        return Usuario.buscar(self.usuario_id)


COLECOES = {modelo.colecao: modelo for modelo in (
    Usuario, Pet, Servico, BairroCobertura, UnidadeMovel, PostoFixo, Agendamento,
    Notificacao)}
