"""Interface de texto no terminal."""
from __future__ import annotations

import os
import sys

import anthropic

from .assistente import Assistente
from .colaboracao import colaborar, dialogar
from .config import Config
from .memoria import COMPARTILHADA, ArquivoJSON, Memoria
from .personalidades import ALT, CAPRI

RESET = "\033[0m"
CINZA = "\033[90m"
NEGRITO = "\033[1m"

AJUDA = f"""
{NEGRITO}Comandos{RESET}
  /capri               falar com a Capri
  /alt                 falar com a Alt
  /juntas <pedido>     modo colaborativo (Capri organiza, Alt analisa, Capri consolida)
  /conversar <tema>    Capri e Alt conversam entre si sobre o tema
  /memoria             mostra o que as duas guardaram
  /tarefas             mostra a lista de tarefas
  /nova                começa uma conversa nova (mantém a memória)
  /apagar-historico    apaga o histórico de conversa da assistente ativa
  /ajuda               mostra esta ajuda
  /sair                fecha o programa (Ctrl+C também interrompe a qualquer momento)
Qualquer outro texto é enviado para a assistente ativa.
"""


def _cor(nome: str) -> str:
    return CAPRI.cor if nome == CAPRI.nome else ALT.cor


def _falar(nome: str, texto: str) -> None:
    print(f"\n{_cor(nome)}{NEGRITO}{nome}:{RESET} {texto}\n")


def _mostrar_ferramenta(nome: str, ferramenta: str, entrada: dict) -> None:
    detalhe = ", ".join(f"{k}={str(v)[:60]}" for k, v in entrada.items())
    print(f"{CINZA}  · {nome} usou {ferramenta}({detalhe}){RESET}")


def _pensando(nome: str) -> None:
    print(f"{CINZA}  {nome} está pensando...{RESET}", flush=True)


def _mostrar_memoria(memoria: Memoria) -> None:
    for dono, titulo in (("capri", "Capri"), ("alt", "Alt"), (COMPARTILHADA, "Compartilhada")):
        fatos = memoria.fatos(dono)
        print(f"\n{NEGRITO}{titulo}{RESET}")
        if not fatos:
            print("  (vazia)")
        for f in fatos:
            print(f"  [{f['id']}] {f['fato']}")
    print()


def _mostrar_tarefas(config: Config) -> None:
    tarefas = ArquivoJSON(config.pasta_dados / "tarefas.json").ler()
    if not tarefas:
        print("\n  Nenhuma tarefa.\n")
        return
    print()
    for t in tarefas:
        marca = "x" if t["feita"] else " "
        prazo = f" (prazo: {t['prazo']})" if t.get("prazo") else ""
        print(f"  [{marca}] {t['id']}. {t['titulo']}{prazo}")
    print()


def _erro_api(e: Exception) -> str:
    if isinstance(e, anthropic.AuthenticationError):
        return "A chave da API foi recusada. Confira ANTHROPIC_API_KEY no arquivo .env."
    if isinstance(e, anthropic.PermissionDeniedError):
        return "Sua conta não tem permissão para esse modelo. Tente outro em MODELO no .env."
    if isinstance(e, anthropic.NotFoundError):
        return "Modelo não encontrado. Confira MODELO no arquivo .env."
    if isinstance(e, anthropic.RateLimitError):
        return "Limite de uso atingido. Espere um pouco e tente de novo (ou confira os créditos da conta)."
    if isinstance(e, anthropic.APIConnectionError):
        return "Não consegui me conectar à API. Confira sua internet."
    if isinstance(e, anthropic.APIStatusError):
        return f"A API respondeu com erro {e.status_code}: {e.message}"
    return f"Erro inesperado: {e}"


def principal() -> None:
    if os.name == "nt":
        os.system("")  # ativa cores no terminal do Windows

    if not os.getenv("ANTHROPIC_API_KEY"):
        print(
            "Não encontrei a chave da API.\n"
            "1. Copie o arquivo .env.example para .env\n"
            "2. Coloque sua chave em ANTHROPIC_API_KEY=...\n"
            "Veja o README para o passo a passo."
        )
        sys.exit(1)

    config = Config()
    memoria = Memoria(config.pasta_dados)
    cliente = anthropic.Anthropic()
    capri = Assistente(CAPRI, memoria, config, cliente, _mostrar_ferramenta)
    alt = Assistente(ALT, memoria, config, cliente, _mostrar_ferramenta)
    capri.colega, alt.colega = alt, capri
    ativa = capri

    print(f"{NEGRITO}Capri & Alt{RESET}  ·  modelo {config.modelo}  ·  digite /ajuda para ver os comandos")

    while True:
        try:
            entrada = input(f"{ativa.persona.cor}{ativa.persona.nome}{RESET} > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAté logo.")
            return
        if not entrada:
            continue

        comando, _, resto = entrada.partition(" ")
        comando = comando.lower()
        resto = resto.strip()

        try:
            if comando in ("/sair", "/exit", "/quit"):
                print("Até logo.")
                return
            elif comando == "/ajuda":
                print(AJUDA)
            elif comando == "/capri":
                ativa = capri
                print("  Falando com a Capri.")
            elif comando == "/alt":
                ativa = alt
                print("  Falando com a Alt.")
            elif comando == "/memoria":
                _mostrar_memoria(memoria)
            elif comando == "/tarefas":
                _mostrar_tarefas(config)
            elif comando == "/nova":
                capri.nova_sessao()
                alt.nova_sessao()
                print("  Conversa nova iniciada (memória mantida).")
            elif comando == "/apagar-historico":
                ativa.nova_sessao(apagar_historico=True)
                print(f"  Histórico da {ativa.persona.nome} apagado.")
            elif comando == "/juntas":
                if not resto:
                    print("  Use: /juntas <seu pedido>")
                    continue
                print(f"{CINZA}  Modo colaborativo: Capri organiza, Alt analisa, Capri consolida.{RESET}")
                _pensando("Capri")
                for nome, texto in colaborar(capri, alt, resto):
                    _falar(nome, texto)
            elif comando == "/conversar":
                if not resto:
                    print("  Use: /conversar <tema>")
                    continue
                for nome, texto in dialogar(capri, alt, resto):
                    _falar(nome, texto)
            elif comando.startswith("/"):
                print("  Comando desconhecido. Digite /ajuda.")
            else:
                _pensando(ativa.persona.nome)
                _falar(ativa.persona.nome, ativa.responder(entrada))
        except KeyboardInterrupt:
            print(f"\n{CINZA}  Interrompido.{RESET}")
        except anthropic.APIError as e:
            print(f"\n  {_erro_api(e)}\n")
