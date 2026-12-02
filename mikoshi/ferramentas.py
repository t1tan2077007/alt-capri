"""Ferramentas que as assistentes podem usar, com nível de permissão.

Níveis (do documento do projeto):
    1  Conversar, pesquisar e analisar
    2  Organizar informações e criar arquivos
    3  Executar tarefas e automações previamente autorizadas
    4  Desenvolver, testar e propor modificações no próprio sistema
    5  Implementar atualizações após aprovação do responsável

Só são oferecidas ao modelo as ferramentas com nível <= NIVEL_PERMISSAO do .env.
Para criar uma ferramenta nova, escreva a função e registre-a com @ferramenta(...).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Callable

from .memoria import COMPARTILHADA, ArquivoJSON

if TYPE_CHECKING:
    from .assistente import Assistente


@dataclass
class Ferramenta:
    nome: str
    descricao: str
    parametros: dict
    nivel: int
    funcao: Callable[..., object]
    apenas: tuple[str, ...] = ()  # se preenchido, só essas assistentes recebem a ferramenta
    obrigatorios: list[str] = field(default_factory=list)

    def definicao_api(self) -> dict:
        return {
            "name": self.nome,
            "description": self.descricao,
            "input_schema": {
                "type": "object",
                "properties": self.parametros,
                "required": self.obrigatorios,
                "additionalProperties": False,
            },
            "strict": True,
        }


REGISTRO: dict[str, Ferramenta] = {}


def ferramenta(nome, descricao, parametros=None, nivel=1, apenas=(), obrigatorios=None):
    def registrar(funcao):
        REGISTRO[nome] = Ferramenta(
            nome=nome,
            descricao=descricao,
            parametros=parametros or {},
            nivel=nivel,
            funcao=funcao,
            apenas=tuple(apenas),
            obrigatorios=list(obrigatorios if obrigatorios is not None else (parametros or {}).keys()),
        )
        return funcao

    return registrar


def disponiveis(id_assistente: str, nivel_permissao: int, incluir_consulta: bool = True) -> list[Ferramenta]:
    return [
        f
        for f in REGISTRO.values()
        if f.nivel <= nivel_permissao
        and (not f.apenas or id_assistente in f.apenas)
        and (incluir_consulta or f.nome != "consultar_colega")
    ]


def executar(assistente: "Assistente", nome: str, entrada: dict) -> tuple[str, bool]:
    """Executa a ferramenta e devolve (texto_do_resultado, deu_erro)."""
    f = REGISTRO.get(nome)
    if f is None or f.nivel > assistente.config.nivel_permissao:
        return f"Ferramenta '{nome}' não está disponível.", True
    try:
        resultado = f.funcao(assistente, **entrada)
    except Exception as e:  # o erro volta para o modelo, que pode tentar de outro jeito
        return f"Erro ao executar {nome}: {e}", True
    if not isinstance(resultado, str):
        resultado = json.dumps(resultado, ensure_ascii=False, indent=2)
    return resultado, False


# ---------------------------------------------------------------- nível 1
@ferramenta(
    "data_hora",
    "Informa a data e a hora atuais do computador do usuário.",
)
def _data_hora(assistente):
    agora = datetime.now()
    dias = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
    return f"{dias[agora.weekday()]}, {agora:%d/%m/%Y %H:%M}"


@ferramenta(
    "buscar_memoria",
    "Procura na sua memória pessoal e na memória compartilhada fatos que contenham as palavras indicadas.",
    {"termo": {"type": "string", "description": "Palavras a procurar."}},
)
def _buscar_memoria(assistente, termo):
    achados = assistente.memoria.buscar(assistente.persona.id, termo)
    return achados or "Nada encontrado na memória."


@ferramenta(
    "consultar_colega",
    "Envia uma pergunta ou pedido de análise para a outra assistente e devolve a resposta dela. "
    "Use quando a especialidade da colega ajudar. Explique o contexto, porque ela não vê esta conversa.",
    {"mensagem": {"type": "string", "description": "O que você quer perguntar ou pedir à colega, com contexto."}},
)
def _consultar_colega(assistente, mensagem):
    if assistente.colega is None:
        return "A colega não está disponível agora."
    resposta = assistente.colega.consulta_interna(de=assistente.persona.nome, mensagem=mensagem)
    return f"{assistente.colega.persona.nome} respondeu:\n{resposta}"


# ---------------------------------------------------------------- nível 2
@ferramenta(
    "lembrar",
    "Guarda um fato duradouro na memória de longo prazo. Use compartilhar=true quando a outra "
    "assistente também deve saber disso (ex.: preferências gerais do usuário).",
    {
        "fato": {"type": "string", "description": "O fato, escrito de forma curta e autoexplicativa."},
        "compartilhar": {"type": "boolean", "description": "true para a memória compartilhada."},
    },
    nivel=2,
)
def _lembrar(assistente, fato, compartilhar):
    dono = COMPARTILHADA if compartilhar else assistente.persona.id
    item = assistente.memoria.lembrar(dono, fato, autora=assistente.persona.nome)
    return f"Guardado na memória {'compartilhada' if compartilhar else 'pessoal'} (id {item['id']})."


@ferramenta(
    "esquecer",
    "Apaga um fato da memória pelo id. Só use quando o usuário pedir ou o fato estiver errado.",
    {
        "id": {"type": "integer", "description": "Id do fato (o número entre colchetes)."},
        "compartilhada": {"type": "boolean", "description": "true se o fato está na memória compartilhada."},
    },
    nivel=2,
)
def _esquecer(assistente, id, compartilhada):
    dono = COMPARTILHADA if compartilhada else assistente.persona.id
    return "Apagado." if assistente.memoria.esquecer(dono, id) else "Não encontrei esse id."


def _tarefas(assistente) -> ArquivoJSON:
    return ArquivoJSON(assistente.config.pasta_dados / "tarefas.json")


@ferramenta(
    "criar_tarefa",
    "Cria uma tarefa na lista de tarefas do usuário.",
    {
        "titulo": {"type": "string", "description": "O que precisa ser feito."},
        "prazo": {"type": "string", "description": "Prazo em texto livre (ex.: 2026-12-10), ou vazio."},
    },
    nivel=2,
)
def _criar_tarefa(assistente, titulo, prazo):
    arq = _tarefas(assistente)
    tarefas = arq.ler()
    nova = {
        "id": max((t["id"] for t in tarefas), default=0) + 1,
        "titulo": titulo,
        "prazo": prazo or None,
        "feita": False,
        "criada_por": assistente.persona.nome,
        "criada_em": datetime.now().isoformat(timespec="seconds"),
    }
    tarefas.append(nova)
    arq.gravar(tarefas)
    return nova


@ferramenta(
    "listar_tarefas",
    "Lista as tarefas do usuário.",
    {"incluir_feitas": {"type": "boolean", "description": "true para mostrar também as concluídas."}},
    nivel=1,
)
def _listar_tarefas(assistente, incluir_feitas):
    tarefas = _tarefas(assistente).ler()
    if not incluir_feitas:
        tarefas = [t for t in tarefas if not t["feita"]]
    return tarefas or "Nenhuma tarefa."


@ferramenta(
    "concluir_tarefa",
    "Marca uma tarefa como concluída.",
    {"id": {"type": "integer", "description": "Id da tarefa."}},
    nivel=2,
)
def _concluir_tarefa(assistente, id):
    arq = _tarefas(assistente)
    tarefas = arq.ler()
    for t in tarefas:
        if t["id"] == id:
            t["feita"] = True
            arq.gravar(tarefas)
            return f"Tarefa {id} concluída."
    return f"Não encontrei a tarefa {id}."
