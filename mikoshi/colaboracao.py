"""Comunicação interna: as duas assistentes trabalhando juntas.

- colaborar(): o fluxo do documento do projeto. Capri organiza os requisitos, Alt analisa a
  viabilidade técnica e faz uma proposta, e Capri consolida a resposta final para o usuário.
- dialogar(): Capri e Alt conversam entre si sobre um tema por algumas rodadas.

As duas funções são geradores: devolvem (nome_da_assistente, texto) a cada etapa, para a
interface mostrar o andamento em tempo real.
"""
from typing import Iterator

from .assistente import Assistente


def colaborar(capri: Assistente, alt: Assistente, pedido: str) -> Iterator[tuple[str, str]]:
    requisitos = capri.resposta_avulsa(
        "Modo colaborativo. O usuário fez o pedido abaixo para você e a Alt resolverem juntas.\n"
        "Sua parte agora: organize os requisitos, o objetivo, as restrições e as dúvidas em aberto. "
        "Seja enxuta; a Alt vai ler isto para fazer a análise técnica.\n\n"
        f"<pedido>\n{pedido}\n</pedido>"
    )
    yield capri.persona.nome, requisitos

    proposta = alt.resposta_avulsa(
        "Modo colaborativo. O usuário fez o pedido abaixo, e a Capri já organizou os requisitos.\n"
        "Sua parte agora: analise a viabilidade técnica, aponte riscos e proponha uma solução "
        "(com alternativas, se houver).\n\n"
        f"<pedido>\n{pedido}\n</pedido>\n\n<requisitos_da_capri>\n{requisitos}\n</requisitos_da_capri>"
    )
    yield alt.persona.nome, proposta

    final = capri.resposta_avulsa(
        "Modo colaborativo, etapa final. Revise a proposta da Alt contra os requisitos e escreva a "
        "solução consolidada para o usuário, deixando claro o que foi contribuição de cada uma e "
        "qual é o próximo passo.\n\n"
        f"<pedido>\n{pedido}\n</pedido>\n\n<requisitos>\n{requisitos}\n</requisitos>\n\n"
        f"<proposta_da_alt>\n{proposta}\n</proposta_da_alt>"
    )
    yield capri.persona.nome, final


def dialogar(capri: Assistente, alt: Assistente, tema: str, rodadas: int = 3) -> Iterator[tuple[str, str]]:
    falas: list[tuple[str, str]] = []
    vez, outra = capri, alt
    for _ in range(rodadas * 2):
        transcricao = "\n\n".join(f"{nome}: {texto}" for nome, texto in falas) or "(ninguém falou ainda)"
        texto = vez.resposta_avulsa(
            f"Você está conversando com sua colega {outra.persona.nome} sobre um tema proposto pelo "
            "usuário, que vai ler a conversa. Fale só a sua próxima fala (curta, de 1 a 3 parágrafos), "
            "reagindo ao que ela disse e trazendo o seu ponto de vista.\n\n"
            f"<tema>\n{tema}\n</tema>\n\n<conversa_ate_agora>\n{transcricao}\n</conversa_ate_agora>"
        )
        falas.append((vez.persona.nome, texto))
        yield vez.persona.nome, texto
        vez, outra = outra, vez
