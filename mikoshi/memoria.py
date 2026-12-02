"""Memória simples e persistente, guardada em arquivos JSON na pasta de dados.

Estrutura da pasta:
    dados/
      memoria_capri.json        fatos de longo prazo só da Capri
      memoria_alt.json          fatos de longo prazo só da Alt
      memoria_compartilhada.json fatos que as duas podem ler
      historico_capri.json      últimas conversas com a Capri
      historico_alt.json        últimas conversas com a Alt
      tarefas.json              lista de tarefas

Na v2 isto pode migrar para PostgreSQL + pgvector (busca por significado) sem mudar o resto do código.
"""
import json
import threading
from datetime import datetime
from pathlib import Path

COMPARTILHADA = "compartilhada"

_lock = threading.Lock()


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


class ArquivoJSON:
    """Lê e grava uma lista JSON de forma segura (gravação atômica)."""

    def __init__(self, caminho: Path):
        self.caminho = caminho

    def ler(self) -> list:
        if not self.caminho.exists():
            return []
        try:
            return json.loads(self.caminho.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            # Arquivo corrompido: guarda uma cópia e recomeça em vez de travar.
            backup = self.caminho.with_suffix(".corrompido.json")
            self.caminho.replace(backup)
            return []

    def gravar(self, dados: list) -> None:
        with _lock:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.caminho.with_suffix(".tmp")
            tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.caminho)


class Memoria:
    """Memória de longo prazo (fatos) e histórico de conversa de cada assistente."""

    def __init__(self, pasta: Path):
        self.pasta = Path(pasta)

    def _fatos(self, dono: str) -> ArquivoJSON:
        return ArquivoJSON(self.pasta / f"memoria_{dono}.json")

    def _historico(self, dono: str) -> ArquivoJSON:
        return ArquivoJSON(self.pasta / f"historico_{dono}.json")

    # ---- fatos de longo prazo ----
    def lembrar(self, dono: str, fato: str, autora: str) -> dict:
        arquivo = self._fatos(dono)
        fatos = arquivo.ler()
        novo_id = max((f["id"] for f in fatos), default=0) + 1
        item = {"id": novo_id, "fato": fato.strip(), "autora": autora, "criado_em": _agora()}
        fatos.append(item)
        arquivo.gravar(fatos)
        return item

    def esquecer(self, dono: str, id_fato: int) -> bool:
        arquivo = self._fatos(dono)
        fatos = arquivo.ler()
        restantes = [f for f in fatos if f["id"] != id_fato]
        arquivo.gravar(restantes)
        return len(restantes) != len(fatos)

    def fatos(self, dono: str) -> list:
        return self._fatos(dono).ler()

    def buscar(self, dono: str, termo: str) -> list:
        """Busca simples por palavras (sem acento-sensibilidade avançada)."""
        palavras = [p for p in termo.lower().split() if len(p) > 2] or [termo.lower()]
        resultado = []
        for origem in (dono, COMPARTILHADA):
            for f in self.fatos(origem):
                texto = f["fato"].lower()
                if any(p in texto for p in palavras):
                    resultado.append({**f, "origem": origem})
        return resultado

    def resumo_para_prompt(self, dono: str) -> str:
        """Texto com as memórias, incluído nas instruções de sistema da assistente."""
        partes = []
        proprios = self.fatos(dono)
        compartilhados = self.fatos(COMPARTILHADA)
        if proprios:
            partes.append("Sua memória pessoal:\n" + "\n".join(f"- [{f['id']}] {f['fato']}" for f in proprios))
        if compartilhados:
            partes.append(
                "Memória compartilhada com a colega:\n"
                + "\n".join(f"- [c{f['id']}] {f['fato']} (por {f['autora']})" for f in compartilhados)
            )
        return "\n\n".join(partes) if partes else "Ainda não há nada guardado na memória."

    # ---- histórico de conversa ----
    def registrar_troca(self, dono: str, pergunta: str, resposta: str) -> None:
        arquivo = self._historico(dono)
        hist = arquivo.ler()
        hist.append({"em": _agora(), "usuario": pergunta, "assistente": resposta})
        arquivo.gravar(hist[-500:])  # guarda no máximo 500 trocas no disco

    def historico(self, dono: str, ultimas: int) -> list:
        return self._historico(dono).ler()[-ultimas:] if ultimas > 0 else []

    def limpar_historico(self, dono: str) -> None:
        self._historico(dono).gravar([])
