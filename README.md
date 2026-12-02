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

## Como rodar no seu computador (jeito fácil)

1. **Instale o Python** em <https://www.python.org/downloads/>. No Windows, na primeira tela do instalador, **marque "Add Python to PATH"** antes de clicar em Install.
2. **Baixe o projeto**: nesta página do GitHub, clique no botão verde **Code > Download ZIP** e descompacte a pasta onde quiser.
3. **Dê dois cliques em `iniciar.bat`** (Windows) ou em `iniciar.command` (Mac).
   - Na primeira vez ele prepara tudo sozinho (1 ou 2 minutos).
   - Depois ele pede a sua **chave da API** e explica como conseguir uma. Cole a chave e aperte Enter. Ela fica guardada só no seu computador, e não vai ser pedida de novo.
4. Pronto: escreva sua mensagem e aperte Enter. Para abrir outro dia, é só dar dois cliques no `iniciar.bat` de novo.

> Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações > Executar assim mesmo**. Isso aparece com qualquer arquivo baixado da internet.

### O que fazer depois que abrir

A janela mostra o nome da assistente ativa antes do `>` (por exemplo `Capri >`). Escreva como se fosse um chat:

```
Capri > me ajuda a organizar minha semana?
Capri > lembra que eu prefiro respostas curtas
Capri > /alt
Alt > qual a melhor forma de aprender Python?
Alt > /juntas quero montar um plano para lançar um app
Alt > /sair
```

### Jeito manual (para quem já usa terminal)

```
git clone https://github.com/t1tan2077007/alt-capri.git
cd alt-capri
python -m venv .venv
.venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python main.py
```

A chave também pode ser colocada à mão: copie `.env.example` para `.env` e preencha `ANTHROPIC_API_KEY`.
O `.env` está no `.gitignore` e nunca vai para o GitHub. Não compartilhe sua chave com ninguém.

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
iniciar.bat / .command     abre o programa com dois cliques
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
