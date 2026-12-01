"""Regras de negócio do PetMóvel Itajubá.

Nada aqui depende de `request`: as funções recebem objetos e, quando o relógio
importa, um parâmetro `agora`, o que as mantém testáveis isoladamente.
"""
from datetime import date, datetime, time, timedelta

from models import (
    CANCELADO, CONCLUIDO, CONFIRMADO, EM_ATENDIMENTO, EM_DESLOCAMENTO,
    FORMAS_PAGAMENTO, HORAS_ATENDIMENTO, MULTIPLICADORES, PENDENTE,
    PERFIL_CLIENTE, PERFIL_PRESTADOR, STATUS_ATIVOS, TIPO_LOJA, TIPO_MOVEL, TIPOS,
    Agendamento, BairroCobertura, ItemAgendamento, Notificacao, Pet, PostoFixo,
    Servico, UnidadeMovel, Usuario, db,
)

JANELA = timedelta(hours=1)
ANTECEDENCIA_MAXIMA = timedelta(days=365)


class RegraNegocioError(Exception):
    """Violação de regra de negócio; a mensagem é exibida ao usuário."""


# --- Preço -----------------------------------------------------------------

def calcular_preco(preco_base: float, porte: str) -> float:
    if porte not in MULTIPLICADORES:
        raise RegraNegocioError("Porte do pet inválido.")
    # Conta em centavos inteiros, com meio centavo arredondado para cima: é exata
    # e dá o mesmo resultado que o JavaScript da tela (precoPorPorte em app.js).
    centavos = round(preco_base * 100)
    percentual = round(MULTIPLICADORES[porte] * 100)
    return (centavos * percentual + 50) // 100 / 100


def calcular_total(servicos: list, porte: str) -> float:
    return round(sum(calcular_preco(s.preco_base, porte) for s in servicos), 2)


# --- Cobertura -------------------------------------------------------------

def buscar_bairro(nome: str | None) -> BairroCobertura | None:
    """Localiza o bairro pelo nome, ignorando maiúsculas e espaços nas pontas."""
    chave = (nome or "").strip().casefold()
    if not chave:
        return None
    for bairro in BairroCobertura.listar():
        if bairro.nome_bairro.strip().casefold() == chave:
            return bairro
    return None


def bairro_coberto(nome: str | None) -> bool:
    bairro = buscar_bairro(nome)
    return bool(bairro and bairro.ativo)


# --- Disponibilidade -------------------------------------------------------

def _modelo_recurso(tipo: str):
    return UnidadeMovel if tipo == TIPO_MOVEL else PostoFixo


def capacidade(tipo: str) -> int:
    """Quantidade de recursos ativos (vans ou baias) da modalidade."""
    return _modelo_recurso(tipo).contar({"ativo": True})


def ocupados(tipo: str, data_hora: datetime, ignorar_id: int | None = None) -> int:
    """Atendimentos ativos da modalidade a menos de 1 hora de `data_hora`."""
    filtro = {
        "tipo_atendimento": tipo,
        "status": {"$in": list(STATUS_ATIVOS)},
        "data_hora": {"$gt": data_hora - JANELA, "$lt": data_hora + JANELA},
    }
    if ignorar_id is not None:
        filtro["_id"] = {"$ne": ignorar_id}
    return Agendamento.contar(filtro)


def horarios_disponiveis(tipo: str, dia: date, agora: datetime | None = None) -> list[dict]:
    """Os 10 horários do dia e se cada um ainda aceita agendamento.

    Lê de uma vez os atendimentos ativos do dia (mais a janela de 1 hora nas
    pontas) e conta em memória: uma consulta ao banco em vez de dez.
    """
    agora = agora or datetime.now()
    vagas = capacidade(tipo)
    inicio = datetime.combine(dia, time(HORAS_ATENDIMENTO[0], 0))
    fim = datetime.combine(dia, time(HORAS_ATENDIMENTO[-1], 0))
    marcados = [doc["data_hora"] for doc in db["agendamentos"].find({
        "tipo_atendimento": tipo,
        "status": {"$in": list(STATUS_ATIVOS)},
        "data_hora": {"$gt": inicio - JANELA, "$lt": fim + JANELA},
    }, {"data_hora": 1})]
    horarios = []
    for hora in HORAS_ATENDIMENTO:
        slot = datetime.combine(dia, time(hora, 0))
        ocupacao = sum(abs(marcado - slot) < JANELA for marcado in marcados)
        horarios.append({"hora": f"{hora:02d}:00", "livre": slot > agora and ocupacao < vagas})
    return horarios


# --- Notificações ----------------------------------------------------------

def notificar(usuario_id: int, mensagem: str) -> Notificacao:
    """Grava uma notificação para o usuário (coleção `notificacoes`)."""
    return Notificacao(usuario_id=usuario_id, mensagem=mensagem).salvar()


def _rotulo_agendamento(ag: Agendamento) -> str:
    return f"Agendamento #{ag.id} ({ag.pet.nome}, {ag.data_hora:%d/%m/%Y %H:%M})"


# --- Criação de agendamento ------------------------------------------------

def _para_int(valor):
    """Id vindo de formulário: inteiro positivo que cabe no banco, ou None."""
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return None
    return numero if 0 < numero < 2**63 else None


def criar_agendamento(cliente: Usuario, pet_id, servico_ids: list, tipo: str,
                      data_hora: datetime, forma_pagamento: str, bairro: str = "",
                      endereco: str = "", agora: datetime | None = None) -> Agendamento:
    """Valida e grava um agendamento Pendente. Em falha, nada é gravado."""
    agora = agora or datetime.now()

    pet = Pet.buscar(_para_int(pet_id))
    if pet is None or pet.cliente_id != cliente.id:
        raise RegraNegocioError("Selecione um pet válido.")

    ids = list(dict.fromkeys(_para_int(i) for i in (servico_ids or [])))
    if not ids:
        raise RegraNegocioError("Selecione ao menos um serviço.")
    servicos = [Servico.buscar(i) for i in ids]
    if any(s is None for s in servicos):
        raise RegraNegocioError("Serviço selecionado não existe.")

    if tipo not in TIPOS:
        raise RegraNegocioError("Modalidade de atendimento inválida.")
    if forma_pagamento not in FORMAS_PAGAMENTO:
        raise RegraNegocioError("Forma de pagamento inválida.")

    horario_cheio = data_hora.minute == 0 and data_hora.second == 0
    if not horario_cheio or data_hora.hour not in HORAS_ATENDIMENTO:
        raise RegraNegocioError("Escolha um horário cheio entre 08:00 e 17:00.")
    if data_hora <= agora:
        raise RegraNegocioError("Escolha uma data e um horário futuros.")
    if data_hora.date() > agora.date() + ANTECEDENCIA_MAXIMA:
        raise RegraNegocioError("Agende com no máximo um ano de antecedência.")

    bairro_nome = endereco_final = None
    if tipo == TIPO_MOVEL:
        endereco_final = (endereco or "").strip()
        if not endereco_final:
            raise RegraNegocioError(
                "Informe o endereço completo para o atendimento em domicílio.")
        registro = buscar_bairro(bairro)
        if registro is None or not registro.ativo:
            nome = (bairro or "").strip() or "informado"
            raise RegraNegocioError(
                f"O bairro {nome} está fora da área de cobertura da unidade móvel.")
        bairro_nome = registro.nome_bairro

    if ocupados(tipo, data_hora) >= capacidade(tipo):
        recurso = "unidade móvel" if tipo == TIPO_MOVEL else "baia da loja"
        raise RegraNegocioError(
            f"Não há {recurso} disponível nesse horário. Escolha outro horário.")

    ag = Agendamento(
        cliente_id=cliente.id, pet_id=pet.id, data_hora=data_hora,
        tipo_atendimento=tipo, endereco_atendimento=endereco_final,
        bairro_atendimento=bairro_nome, status=PENDENTE,
        forma_pagamento=forma_pagamento,
        valor_total=calcular_total(servicos, pet.porte),
    )
    for servico in servicos:
        ag.itens.append(ItemAgendamento.de_servico(
            servico, calcular_preco(servico.preco_base, pet.porte)))
    ag.salvar()
    notificar(cliente.id, f"{_rotulo_agendamento(ag)}: solicitação recebida. "
                          f"Status: {PENDENTE} — aguardando confirmação da equipe.")
    return ag


# --- Máquina de estados ----------------------------------------------------

PAPEL_PRESTADOR = "prestador"
PAPEL_DONO = "dono"

# Única fonte da verdade das transições. Qualquer combinação fora desta tabela
# é recusada: (ação, rótulo, de, para, papéis autorizados, modalidades).
TRANSICOES = (
    ("confirmar", "Confirmar (validar rota e escala)", PENDENTE, CONFIRMADO,
     (PAPEL_PRESTADOR,), TIPOS),
    ("recusar", "Recusar atendimento", PENDENTE, CANCELADO,
     (PAPEL_PRESTADOR,), TIPOS),
    ("iniciar_deslocamento", "Iniciar deslocamento", CONFIRMADO, EM_DESLOCAMENTO,
     (PAPEL_PRESTADOR,), (TIPO_MOVEL,)),
    ("iniciar_atendimento", "Chegada no local", EM_DESLOCAMENTO, EM_ATENDIMENTO,
     (PAPEL_PRESTADOR,), (TIPO_MOVEL,)),
    ("iniciar_atendimento", "Iniciar atendimento", CONFIRMADO, EM_ATENDIMENTO,
     (PAPEL_PRESTADOR,), (TIPO_LOJA,)),
    ("concluir", "Finalizar procedimentos", EM_ATENDIMENTO, CONCLUIDO,
     (PAPEL_PRESTADOR,), TIPOS),
    ("cancelar", "Cancelar", PENDENTE, CANCELADO, (PAPEL_DONO,), TIPOS),
    ("cancelar", "Cancelar", CONFIRMADO, CANCELADO,
     (PAPEL_DONO, PAPEL_PRESTADOR), TIPOS),
)

_DETALHES = {
    "recusar": "A equipe não pôde aceitar a solicitação.",
    "cancelar": "O agendamento foi cancelado.",
    "iniciar_deslocamento": "A unidade móvel está a caminho do seu endereço.",
    "iniciar_atendimento": "O atendimento do seu pet começou.",
    "concluir": "Atendimento finalizado. Obrigado pela preferência!",
}


def _papel(ag: Agendamento, usuario: Usuario) -> str | None:
    if usuario.perfil == PERFIL_PRESTADOR:
        return PAPEL_PRESTADOR
    if usuario.perfil == PERFIL_CLIENTE and usuario.id == ag.cliente_id:
        return PAPEL_DONO
    return None


def _transicoes_validas(ag: Agendamento, usuario: Usuario) -> list[tuple]:
    papel = _papel(ag, usuario)
    return [t for t in TRANSICOES
            if t[2] == ag.status and papel in t[4] and ag.tipo_atendimento in t[5]]


def acoes_disponiveis(ag: Agendamento, usuario: Usuario) -> list[tuple[str, str]]:
    """Pares (ação, rótulo) que `executar_acao` aceitaria para este usuário."""
    return [(t[0], t[1]) for t in _transicoes_validas(ag, usuario)]


def _alocar_recurso(ag: Agendamento):
    """Primeiro recurso ativo da modalidade sem outro atendimento na janela."""
    campo = "unidade_movel_id" if ag.tipo_atendimento == TIPO_MOVEL else "posto_fixo_id"
    em_uso = set(db["agendamentos"].distinct(campo, {
        "_id": {"$ne": ag.id},
        "tipo_atendimento": ag.tipo_atendimento,
        "status": {"$in": [CONFIRMADO, EM_DESLOCAMENTO, EM_ATENDIMENTO]},
        "data_hora": {"$gt": ag.data_hora - JANELA, "$lt": ag.data_hora + JANELA},
        campo: {"$ne": None},
    }))
    modelo = _modelo_recurso(ag.tipo_atendimento)
    for recurso in modelo.listar({"ativo": True}):
        if recurso.id not in em_uso:
            return recurso
    return None


def _confirmar(ag: Agendamento) -> str:
    """validarRotaEEscala(): confere a cobertura e reserva van ou baia."""
    if ag.tipo_atendimento == TIPO_MOVEL and not bairro_coberto(ag.bairro_atendimento):
        raise RegraNegocioError(
            f"O bairro {ag.bairro_atendimento} está fora da área de cobertura "
            "da unidade móvel. Recuse o atendimento ou reative o bairro.")
    recurso = _alocar_recurso(ag)
    if recurso is None:
        nome = "unidade móvel" if ag.tipo_atendimento == TIPO_MOVEL else "baia"
        raise RegraNegocioError(f"Não há {nome} livre nesse horário para confirmar.")
    if ag.tipo_atendimento == TIPO_MOVEL:
        ag.unidade_movel_id = recurso.id
        return f"Solicitação aprovada — {recurso.modelo} reservada para o seu endereço."
    ag.posto_fixo_id = recurso.id
    return f"Solicitação aprovada — {recurso.identificacao_mesa} reservada."


def executar_acao(ag: Agendamento, acao: str, usuario: Usuario) -> Agendamento:
    """Aplica uma transição da tabela, notifica o cliente e faz commit."""
    transicao = next((t for t in _transicoes_validas(ag, usuario) if t[0] == acao), None)
    if transicao is None:
        raise RegraNegocioError(
            f"Ação não permitida para um agendamento com status {ag.status}.")
    novo_status = transicao[3]
    detalhe = _confirmar(ag) if acao == "confirmar" else _DETALHES[acao]
    ag.status = novo_status
    ag.salvar()
    notificar(ag.cliente_id, f"{_rotulo_agendamento(ag)}: {detalhe} Status: {novo_status}.")
    return ag


# --- Visão do prestador ----------------------------------------------------

def agenda_do_dia(dia: date, tipo: str | None = None) -> list[Agendamento]:
    inicio = datetime.combine(dia, time.min)
    filtro = {"data_hora": {"$gte": inicio, "$lt": inicio + timedelta(days=1)}}
    if tipo:
        filtro["tipo_atendimento"] = tipo
    return Agendamento.listar(filtro, [("data_hora", 1), ("_id", 1)])


def resumo_do_dia(dia: date) -> dict:
    validos = [a for a in agenda_do_dia(dia) if a.status != CANCELADO]
    return {
        "total": len(validos),
        "pendentes": sum(a.status == PENDENTE for a in validos),
        "loja": sum(a.tipo_atendimento == TIPO_LOJA for a in validos),
        "movel": sum(a.tipo_atendimento == TIPO_MOVEL for a in validos),
    }
