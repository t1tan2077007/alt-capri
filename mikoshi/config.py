"""Configuração lida do arquivo .env (ou das variáveis de ambiente)."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_ENV = RAIZ / ".env"

load_dotenv(ARQUIVO_ENV)


@dataclass
class Config:
    modelo: str = os.getenv("MODELO", "claude-opus-5-5")
    esforco: str = os.getenv("ESFORCO", "medium")
    nivel_permissao: int = int(os.getenv("NIVEL_PERMISSAO", "2"))
    pasta_dados: Path = RAIZ / os.getenv("PASTA_DADOS", "dados")
    max_tokens: int = 16000
    # Quantas trocas antigas de conversa são recarregadas ao abrir o programa.
    historico_recarregado: int = 20
    # Limite de rodadas de ferramenta numa única resposta (proteção contra loops).
    max_rodadas_ferramentas: int = 10
