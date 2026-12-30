#  Analista de vendas com IA

**Pergunte sobre as vendas em português e receba números que vieram do banco de dados, não da imaginação da IA.**

[![Testes](https://github.com/pablomigueldias/analista-de-vendas-ia/actions/workflows/testes.yml/badge.svg)](https://github.com/pablomigueldias/analista-de-vendas-ia/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000?logo=duckdb&logoColor=black)
![Streamlit](https://img.shields.io/badge/Streamlit-painel-FF4B4B?logo=streamlit&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-141_testes-0A9EDC?logo=pytest&logoColor=white)

Um painel de vendas e um agente de IA sobre **98 mil pedidos reais** do e-commerce brasileiro, com uma prova de 40 perguntas que mede se a IA acerta.

![Conversa em que a IA informa o melhor mês de vendas e mostra a consulta usada](docs/conversa.png)

## O problema

Perguntei a um modelo de IA: *"Qual foi a receita de março de 2018?"*

| | Resposta |
|---|---|
| IA sozinha, 1ª tentativa | R$ 1.357.797,29 ❌ |
| IA sozinha, 2ª tentativa | R$ 1.678.485,68 ❌ |
| **Este projeto** | **R$ 981.051,06** ✅ |

Sem acesso aos dados, a IA inventou dois valores diferentes com a mesma confiança. Em uma empresa, um número desses vira decisão errada.

## A solução

A IA nunca faz a conta. Ela escolhe **qual consulta usar**, o código calcula e um fiscal confere a resposta antes de mostrar.

```mermaid
flowchart LR
    P([Pergunta]) --> IA[IA escolhe a ferramenta]
    IA --> V{Pedido válido?}
    V -- não --> IA
    V -- sim --> SQL[(SQL no DuckDB)]
    SQL --> R[IA escreve a resposta]
    R --> C{Os números vieram<br/>das consultas?}
    C -- sim --> OK([Resposta + consulta usada])
    C -- não, 1ª vez --> IA
    C -- não, de novo --> B([Resposta barrada])
```

- **Cinco ferramentas:** resumo, evolução mensal, ranking, comparação de períodos e entregas.
- **Validação:** datas, estados, categorias e parâmetros são conferidos antes de chegar ao banco. A IA não escreve SQL.
- **Conferência de números:** valor que não aparece nas consultas é barrado.
- **Transparência:** cada resposta mostra a consulta, os filtros e o modelo usado.
- **Modelos reserva:** são seis modelos gratuitos. Se um está ocupado, outro assume.

## O que os dados mostram

- **Entrega atrasada anda junto com cliente insatisfeito.** A nota média é **4,29** no prazo e **2,27** com atraso. É uma relação forte, não uma prova de causa.
- **O atraso não é igual no país.** No Rio de Janeiro, 12,1% das entregas atrasam. Em São Paulo, 4,5%.
- **São Paulo concentra 38,3% da receita**, quase três vezes a do Rio de Janeiro.
- **A Black Friday fez o melhor mês da base:** novembro de 2017, com R$ 1 milhão. Só no dia 24 foram 1.166 pedidos.

![Painel com receita, pedidos, ticket médio, clientes, evolução mensal e rankings](docs/painel.png)

## Como sei que a IA acerta

"Parece que funciona" não basta. O projeto tem [40 perguntas](avaliacao/perguntas.toml) com gabarito calculado em SQL, separado do código do agente. Elas incluem perguntas sem resposta na base e uma tentativa de enganar a IA.

O corretor separa **errar** de **não responder**, porque dizer "não sei" é melhor do que dar um número falso.

| Tipo | Perguntas | Respondidas | Certas |
|---|---:|---:|---:|
| Valor direto | 10 | 10 | 10 |
| Ranking | 8 | em andamento | |
| Evolução no tempo | 6 | em andamento | |
| Comparação | 6 | em andamento | |
| Entregas | 5 | em andamento | |
| Deve recusar | 5 | em andamento | |

> Resultado parcial da versão 1. As perguntas de valor direto são as mais fáceis. As respostas completas estão em [`avaliacao/resultados`](avaliacao/resultados).

## Decisões do projeto

| Decisão | Motivo |
|---|---|
| Ferramentas prontas em vez de a IA escrever SQL | Menos liberdade, mas toda consulta possível é conhecida e testada |
| DuckDB | SQL completo direto nos arquivos CSV, sem instalar servidor |
| Receita vem dos itens, não dos pagamentos | Juntar as duas tabelas repete linhas e soma R$ 611 mil a mais |
| Chegar no dia prometido não é atraso | O prazo é gravado como meia-noite. Comparar a hora contaria 1.292 pedidos pontuais como atrasados |
| Período de jan/2017 a ago/2018 | Fora dele a base está incompleta e criaria quedas falsas |
| Agente sem framework | O ciclo é curto, e fazer à mão deixa claro cada passo |

## Como rodar

Você precisa do [uv](https://docs.astral.sh/uv/getting-started/installation/) e, para a conversa, de uma chave gratuita do [OpenRouter](https://openrouter.ai/keys). O painel funciona sem chave.

```bash
git clone https://github.com/pablomigueldias/analista-de-vendas-ia.git
cd analista-de-vendas-ia
uv sync
uv run task dados      # baixa a base da Olist
uv run task tabelas    # cria as tabelas no DuckDB
echo "OPENROUTER_API_KEY=sua_chave" > .env
uv run task painel     # abre em http://localhost:8501
```

| Comando | O que faz |
|---|---|
| `uv run task testar` | Roda os testes, sem usar a IA |
| `uv run task gabarito` | Mostra as 40 perguntas e as respostas certas |
| `uv run task avaliar` | Faz as perguntas à IA e mostra a nota |
| `uv run task --list` | Lista todos os comandos |

## Organização

```text
analista/     consultas, ferramentas, agente e conferência de números
avaliacao/    perguntas, gabarito, corretor e resultados
paginas/      telas do painel e da conversa
sql/          tabelas do DuckDB
scripts/      download da base
tests/        testes automáticos
```

## Limites conhecidos

- A conferência garante que o número existe nas consultas, mas não que ele foi ligado ao item certo na frase.
- Ainda não há ferramenta para ranking por número de pedidos, participação na receita ou atraso por estado.
- A cota gratuita do OpenRouter é de 50 chamadas por dia, e cada pergunta usa pelo menos duas.

## Próximos passos

- [ ] Completar a avaliação da versão 1
- [ ] Criar as ferramentas que faltam e comparar com a versão 2
- [ ] Publicar o app

## Créditos

Dados: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), sem uso comercial. A base não faz parte deste repositório.

Feito por **Pablo Ortiz** · [pabloortiz.dev](https://pabloortiz.dev) · [GitHub](https://github.com/pablomigueldias)
