# Capri & Alt

Duas assistentes de IA pessoais, com identidades próprias, que trabalham sozinhas ou juntas.

- **Capri** (Capricórnio): assistente executiva. Organização, tarefas, planejamento, decisões.
- **Alt**: parceira de pesquisa e desenvolvimento. Código, tecnologia, arquitetura, novas ideias.

Esta é a **v1, só por texto**, rodando no terminal do seu computador. A voz (falar e ouvir) vem na v2.

## O que a v1 já faz

| Recurso | Como usar |
|---|---|
| Conversar com cada assistente, cada uma com sua personalidade | digite normalmente; `/capri` ou `/alt` troca quem responde |
| Memória de longo prazo (pessoal de cada uma + compartilhada) | peça "lembra que..."; veja com `/memoria` |
| Histórico: elas lembram das últimas conversas ao reabrir o programa | automático; `/nova` começa do zero, `/apagar-historico` apaga |
| Lista de tarefas | "anota uma tarefa...", "o que tenho pendente?"; veja com `/tarefas` |
| Uma consulta a outra quando precisa | automático (ferramenta `consultar_colega`) |
| Modo colaborativo: Capri organiza, Alt analisa, Capri consolida | `/juntas <pedido>` |
| As duas conversam entre si sobre um tema | `/conversar <tema>` |
| Níveis de permissão (1 a 5) | `NIVEL_PERMISSAO` no `.env` |

## Como rodar no seu computador

### 1. Instale o Python

Precisa do Python 3.10 ou mais novo. Baixe em <https://www.python.org/downloads/>.
No Windows, na instalação, **marque a opção "Add Python to PATH"**.

Para conferir, abra o terminal (no Windows: tecla Windows, digite `cmd` ou `PowerShell`) e rode:

```
python --version
```

### 2. Baixe o projeto

Com o [Git](https://git-scm.com/downloads) instalado:

```
git clone https://github.com/t1tan2077007/alt-capri.git
cd alt-capri
```

(Sem Git: no GitHub, botão verde **Code > Download ZIP**, descompacte e abra o terminal dentro da pasta.)

### 3. Crie um ambiente e instale as dependências

Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Mac / Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Coloque sua chave da API

1. Crie uma conta em <https://console.anthropic.com> e adicione créditos em **Billing**.
2. Em **API Keys**, clique em **Create Key** e copie a chave (começa com `sk-ant-`).
3. Copie o arquivo `.env.example` para `.env`:
   - Windows: `copy .env.example .env`
   - Mac / Linux: `cp .env.example .env`
4. Abra o `.env` num editor de texto (Bloco de Notas serve) e troque `sk-ant-coloque-sua-chave-aqui` pela sua chave.

O `.env` fica só no seu computador: ele está no `.gitignore` e nunca vai para o GitHub.
Não compartilhe essa chave com ninguém.

### 5. Rode

```
python main.py
```

Da próxima vez, basta abrir o terminal na pasta, ativar o ambiente (passo 3, linha `activate`) e rodar `python main.py`.

## Configurações (arquivo `.env`)

| Variável | Padrão | Para que serve |
|---|---|---|
| `ANTHROPIC_API_KEY` | (obrigatória) | sua chave da API |
| `MODELO` | `claude-opus-5-5` | modelo de IA usado pelas duas |
| `ESFORCO` | `medium` | quanto elas pensam antes de responder: `low` (rápido e barato) até `max` |
| `NIVEL_PERMISSAO` | `2` | o que elas podem fazer (veja abaixo) |
| `PASTA_DADOS` | `dados` | onde ficam memória, histórico e tarefas |

### Níveis de permissão

1. Conversar, pesquisar e analisar (só leitura: ver memória, ver tarefas, data e hora).
2. Organizar informações e criar arquivos (guardar memória, criar e concluir tarefas).
3. Executar tarefas e automações previamente autorizadas. *(nada ainda na v1)*
4. Desenvolver, testar e propor modificações no próprio sistema. *(nada ainda na v1)*
5. Implementar atualizações após aprovação do responsável. *(nada ainda na v1)*

**Desligamento de emergência:** `Ctrl+C` interrompe a resposta em andamento; `/sair` (ou `Ctrl+C` no prompt) fecha tudo.

## Custos

Cada mensagem consome créditos da API, cobrados por tamanho de texto (tokens).
O modelo padrão custa US$ 4 por milhão de tokens de entrada e US$ 20 por milhão de saída.
Uma conversa comum gasta poucos centavos; o modo `/juntas` e o `/conversar` fazem várias chamadas, então custam mais.
Para economizar, use `ESFORCO=low`. Acompanhe o gasto em <https://console.anthropic.com> (Usage).

## Estrutura do código

```
main.py                    ponto de entrada
mikoshi/
  personalidades.py        identidade, personalidade e estilo da Capri e da Alt (edite aqui!)
  assistente.py            núcleo: conversa com o modelo e executa ferramentas
  ferramentas.py           ferramentas e níveis de permissão (adicione novas aqui)
  memoria.py               memória de longo prazo e histórico (arquivos JSON em dados/)
  colaboracao.py           modo colaborativo e conversa entre as duas
  cli.py                   interface no terminal
tests/                     testes sem gastar API: pip install pytest e depois python -m pytest
```

### Como adicionar uma ferramenta

Em `mikoshi/ferramentas.py`:

```python
@ferramenta(
    "nome_da_ferramenta",
    "Descrição clara do que ela faz e quando usar.",
    {"parametro": {"type": "string", "description": "O que é."}},
    nivel=1,                 # nível de permissão necessário
    apenas=("capri",),       # opcional: só uma das assistentes recebe
)
def _minha_ferramenta(assistente, parametro):
    return "resultado em texto"
```

## Próximos passos (v2 em diante)

- Voz: reconhecimento de fala (Whisper), voz sintetizada distinta para cada uma, palavra de ativação "Capri" / "Alt".
- Pesquisa na internet e leitura de arquivos do computador.
- Memória com busca por significado (PostgreSQL + pgvector).
- Interface visual (painel web).
- Autoavaliação e propostas de melhoria, sempre com sua aprovação antes de mudar qualquer coisa.
