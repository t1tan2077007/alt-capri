"""Núcleo de inteligência: uma assistente = personalidade + memória + ferramentas + modelo."""
from __future__ import annotations

from typing import Callable, Optional

import anthropic

from . import ferramentas
from .config import Config
from .memoria import Memoria
from .personalidades import Personalidade

# Se o modelo principal recusar um pedido por política de segurança, a API refaz o pedido
# automaticamente num modelo reserva adequado.
BETAS = ["server-side-fallback-2026-07-01"]


def _texto(conteudo) -> str:
    return "\n".join(b.text for b in conteudo if getattr(b, "type", None) == "text").strip()


class Assistente:
    def __init__(
        self,
        persona: Personalidade,
        memoria: Memoria,
        config: Config,
        cliente: Optional[anthropic.Anthropic] = None,
        ao_usar_ferramenta: Optional[Callable[[str, str, dict], None]] = None,
    ):
        self.persona = persona
        self.memoria = memoria
        self.config = config
        self.cliente = cliente or anthropic.Anthropic()
        self.colega: Optional[Assistente] = None
        self.ao_usar_ferramenta = ao_usar_ferramenta
        self.mensagens: list = []
        self._sistema: Optional[str] = None
        self._recarregar_historico()

    # ------------------------------------------------------------------ prompt
    def _montar_sistema(self) -> str:
        return (
            f"{self.persona.prompt}\n\n"
            f"Seu nível de permissão atual é {self.config.nivel_permissao} de 5.\n\n"
            f"<memoria>\n{self.memoria.resumo_para_prompt(self.persona.id)}\n</memoria>"
        )

    @property
    def sistema(self) -> str:
        # O texto de sistema é montado uma vez por sessão e não muda depois, para manter a conversa
        # estável (o que a API exige para reaproveitar o raciocínio e o cache). O que for guardado
        # na memória durante a sessão já aparece na própria conversa.
        if self._sistema is None:
            self._sistema = self._montar_sistema()
        return self._sistema

    def _recarregar_historico(self) -> None:
        for troca in self.memoria.historico(self.persona.id, self.config.historico_recarregado):
            self.mensagens.append({"role": "user", "content": troca["usuario"]})
            self.mensagens.append({"role": "assistant", "content": troca["assistente"]})

    def nova_sessao(self, apagar_historico: bool = False) -> None:
        """Começa uma conversa do zero (e relê a memória)."""
        if apagar_historico:
            self.memoria.limpar_historico(self.persona.id)
        self.mensagens = []
        self._sistema = None
        if not apagar_historico:
            self._recarregar_historico()

    # ------------------------------------------------------------------ conversa
    def responder(self, texto: str) -> str:
        """Responde ao usuário na conversa principal (com histórico)."""
        self.mensagens.append({"role": "user", "content": texto})
        resposta = self._ciclo(self.mensagens, self.sistema, incluir_consulta=True)
        self.memoria.registrar_troca(self.persona.id, texto, resposta)
        return resposta

    def consulta_interna(self, de: str, mensagem: str) -> str:
        """Responde a um pedido da colega. Não entra no histórico com o usuário.

        A consulta não pode consultar de volta, para evitar que as duas fiquem num pingue-pongue.
        """
        sistema = (
            self.sistema
            + f"\n\nAgora quem está falando com você é sua colega {de}, não o usuário. "
            "Responda a ela de forma útil e direta."
        )
        mensagens = [{"role": "user", "content": f"[Mensagem de {de}]\n{mensagem}"}]
        return self._ciclo(mensagens, sistema, incluir_consulta=False)

    def resposta_avulsa(self, texto: str) -> str:
        """Uma resposta sem histórico (usada no modo colaborativo)."""
        mensagens = [{"role": "user", "content": texto}]
        return self._ciclo(mensagens, self.sistema, incluir_consulta=False)

    # ------------------------------------------------------------------ laço com ferramentas
    def _ciclo(self, mensagens: list, sistema: str, incluir_consulta: bool) -> str:
        defs = ferramentas.disponiveis(self.persona.id, self.config.nivel_permissao, incluir_consulta)
        tools = [f.definicao_api() for f in defs]

        for _ in range(self.config.max_rodadas_ferramentas):
            resp = self.cliente.beta.messages.create(
                model=self.config.modelo,
                max_tokens=self.config.max_tokens,
                system=sistema,
                messages=mensagens,
                tools=tools,
                thinking={"type": "adaptive"},
                output_config={"effort": self.config.esforco},
                betas=BETAS,
                fallbacks="default",
            )
            # Guarda a resposta inteira (inclusive blocos de raciocínio) para manter o contexto.
            mensagens.append({"role": "assistant", "content": resp.content})

            if resp.stop_reason == "refusal":
                return _texto(resp.content) or "(Não posso ajudar com esse pedido.)"

            if resp.stop_reason == "tool_use":
                resultados = []
                for bloco in resp.content:
                    if getattr(bloco, "type", None) != "tool_use":
                        continue
                    entrada = dict(bloco.input or {})
                    if self.ao_usar_ferramenta:
                        self.ao_usar_ferramenta(self.persona.nome, bloco.name, entrada)
                    saida, erro = ferramentas.executar(self, bloco.name, entrada)
                    resultados.append(
                        {"type": "tool_result", "tool_use_id": bloco.id, "content": saida, "is_error": erro}
                    )
                mensagens.append({"role": "user", "content": resultados})
                continue

            if resp.stop_reason == "pause_turn":
                continue

            texto = _texto(resp.content)
            if resp.stop_reason == "max_tokens":
                texto += "\n\n(Resposta cortada por ser longa demais.)"
            return texto or "(sem resposta)"

        return "(Parei porque usei ferramentas demais nesta resposta. Pode reformular o pedido?)"
