"""Testes sem gastar API: um cliente falso imita as respostas do modelo."""
from types import SimpleNamespace as NS

from mikoshi.assistente import Assistente
from mikoshi.colaboracao import colaborar
from mikoshi.config import Config
from mikoshi.memoria import Memoria
from mikoshi.personalidades import ALT, CAPRI


class ClienteFalso:
    """Devolve respostas programadas, em ordem, e registra os pedidos recebidos."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.pedidos = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.pedidos.append(kw)
        return self.respostas.pop(0)


def texto(t):
    return NS(stop_reason="end_turn", content=[NS(type="thinking", thinking=""), NS(type="text", text=t)])


def usa(nome, entrada, id_="t1"):
    return NS(stop_reason="tool_use", content=[NS(type="tool_use", id=id_, name=nome, input=entrada)])


def montar(tmp_path, respostas):
    config = Config(pasta_dados=tmp_path, nivel_permissao=2)
    memoria = Memoria(tmp_path)
    cliente = ClienteFalso(respostas)
    capri = Assistente(CAPRI, memoria, config, cliente)
    alt = Assistente(ALT, memoria, config, cliente)
    capri.colega, alt.colega = alt, capri
    return capri, alt, memoria, cliente


def test_resposta_simples_e_historico(tmp_path):
    capri, _, memoria, cliente = montar(tmp_path, [texto("Olá, Gustavo.")])
    assert capri.responder("oi") == "Olá, Gustavo."
    pedido = cliente.pedidos[0]
    assert pedido["model"] == "claude-opus-5-5"
    assert "Você é Capri" in pedido["system"]
    assert memoria.historico("capri", 10)[0]["assistente"] == "Olá, Gustavo."


def test_lembrar_e_memoria_compartilhada(tmp_path):
    capri, alt, memoria, _ = montar(
        tmp_path,
        [usa("lembrar", {"fato": "Gustavo prefere respostas curtas", "compartilhar": True}), texto("Anotado.")],
    )
    assert capri.responder("prefiro respostas curtas") == "Anotado."
    assert memoria.fatos("compartilhada")[0]["fato"] == "Gustavo prefere respostas curtas"
    # A Alt vê o fato compartilhado nas instruções dela.
    alt.nova_sessao()
    assert "Gustavo prefere respostas curtas" in alt.sistema


def test_capri_consulta_alt(tmp_path):
    capri, _, _, cliente = montar(
        tmp_path,
        [
            usa("consultar_colega", {"mensagem": "Python ou Node para isso?"}),
            texto("Python, sem dúvida."),  # resposta da Alt
            texto("A Alt recomenda Python."),  # resposta final da Capri
        ],
    )
    assert capri.responder("qual linguagem usar?") == "A Alt recomenda Python."
    # A consulta foi feita com as instruções da Alt e sem a ferramenta de consultar de volta.
    pedido_alt = cliente.pedidos[1]
    assert "Você é Alt" in pedido_alt["system"]
    assert all(t["name"] != "consultar_colega" for t in pedido_alt["tools"])


def test_permissao_nivel_1_bloqueia_escrita(tmp_path):
    capri, _, _, cliente = montar(tmp_path, [texto("ok")])
    capri.config.nivel_permissao = 1
    capri.responder("oi")
    nomes = {t["name"] for t in cliente.pedidos[0]["tools"]}
    assert "lembrar" not in nomes and "criar_tarefa" not in nomes
    assert "buscar_memoria" in nomes


def test_tarefas(tmp_path):
    capri, _, _, _ = montar(
        tmp_path,
        [
            usa("criar_tarefa", {"titulo": "Comprar microfone", "prazo": ""}),
            texto("Criei."),
            usa("concluir_tarefa", {"id": 1}),
            texto("Feito."),
        ],
    )
    capri.responder("anota: comprar microfone")
    capri.responder("já comprei")
    import json

    tarefas = json.loads((tmp_path / "tarefas.json").read_text(encoding="utf-8"))
    assert tarefas[0]["feita"] is True


def test_modo_colaborativo(tmp_path):
    capri, alt, _, _ = montar(tmp_path, [texto("requisitos"), texto("proposta"), texto("solução final")])
    etapas = list(colaborar(capri, alt, "quero um lembrete diário"))
    assert [n for n, _ in etapas] == ["Capri", "Alt", "Capri"]
    assert etapas[-1][1] == "solução final"


def test_historico_recarregado(tmp_path):
    capri, _, memoria, _ = montar(tmp_path, [texto("resposta 1")])
    capri.responder("pergunta 1")
    nova = Assistente(CAPRI, memoria, capri.config, ClienteFalso([]))
    assert nova.mensagens[0] == {"role": "user", "content": "pergunta 1"}
