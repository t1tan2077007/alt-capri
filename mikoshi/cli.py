"""Interface de texto no terminal."""
from __future__ import annotations

import os
import sys

import anthropic
from dotenv import set_key

from .assistente import Assistente
from .colaboracao import colaborar, dialogar
from .config import ARQUIVO_ENV, Config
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


BOAS_VINDAS = f"""
{NEGRITO}Capri & Alt{RESET}  {CINZA}(modelo {{modelo}}){RESET}

Agora é só escrever a sua mensagem e apertar Enter. Quem responde é a assistente
cujo nome aparece antes do ">". Alguns exemplos para começar:

  {CINZA}Oi Capri, me ajuda a organizar minha semana?{RESET}
  {CINZA}Lembra que eu prefiro respostas curtas.{RESET}
  {CINZA}/alt{RESET}                          {CINZA}(passa a falar com a Alt){RESET}
  {CINZA}/juntas quero aprender Python em 1 mês{RESET}   {CINZA}(as duas trabalham juntas){RESET}
  {CINZA}/ajuda{RESET}                        {CINZA}(lista todos os comandos){RESET}
  {CINZA}/sair{RESET}                         {CINZA}(fecha o programa){RESET}
"""


def _chave_valida(chave: str) -> bool:
    chave = chave.strip()
    return chave.startswith("sk-ant-") and "coloque" not in chave


def _configurar_chave() -> bool:
    """Primeira execução: pede a chave da API e guarda no arquivo .env."""
    print(
        f"""
{NEGRITO}Bem-vindo! Falta só um passo: a chave da API.{RESET}

A chave é o que permite à Capri e à Alt usarem a inteligência artificial.
1. Abra https://console.anthropic.com e entre (ou crie uma conta).
2. Em "Billing", adicione alguns dólares de crédito.
3. Em "API Keys", clique em "Create Key" e copie a chave (começa com sk-ant-).
4. Cole aqui embaixo (clique com o botão direito ou Ctrl+V) e aperte Enter.
"""
    )
    while True:
        try:
            chave = input("Sua chave: ").strip().strip('"')
        except (EOFError, KeyboardInterrupt):
            print()
            return False
        if _chave_valida(chave):
            break
        if not chave:
            return False
        print("  Essa chave não parece certa: ela deve começar com sk-ant-. Tente de novo (ou Enter vazio para sair).")

    if not ARQUIVO_ENV.exists():
        exemplo = ARQUIVO_ENV.with_name(".env.example")
        ARQUIVO_ENV.write_text(exemplo.read_text(encoding="utf-8") if exemplo.exists() else "", encoding="utf-8")
    set_key(str(ARQUIVO_ENV), "ANTHROPIC_API_KEY", chave, quote_mode="never")
    os.environ["ANTHROPIC_API_KEY"] = chave
    print("  Chave guardada no arquivo .env (fica só no seu computador). Não vou pedir de novo.\n")
    return True


def principal() -> None:
    if os.name == "nt":
        os.system("")  # ativa cores no terminal do Windows

    if not _chave_valida(os.getenv("ANTHROPIC_API_KEY", "")):
        if not _configurar_chave():
            sys.exit(1)

    config = Config()
    memoria = Memoria(config.pasta_dados)
    cliente = anthropic.Anthropic()
    capri = Assistente(CAPRI, memoria, config, cliente, _mostrar_ferramenta)
    alt = Assistente(ALT, memoria, config, cliente, _mostrar_ferramenta)
    capri.colega, alt.colega = alt, capri
    ativa = capri

    print(BOAS_VINDAS.format(modelo=config.modelo))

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
