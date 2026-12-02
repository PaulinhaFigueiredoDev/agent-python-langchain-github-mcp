"""Consulta o GitHub via LangChain, Ollama e MCP."""

import argparse  # Lê a pergunta passada pelo terminal.
import asyncio  # Inicia a função assíncrona que consulta o servidor MCP.
import os  # Lê o token nas variáveis de ambiente.
from pathlib import Path  # Monta o caminho do .env a partir do caminho do script.

from dotenv import load_dotenv  # Carrega as variáveis do arquivo .env.
from langchain.agents import create_agent  # Combina o modelo com suas ferramentas.
from langchain.agents.middleware import LLMToolSelectorMiddleware  # Filtra as ferramentas por etapa.
from langchain_mcp_adapters.client import MultiServerMCPClient  # Descobre e chama ferramentas MCP.
from langchain_ollama import ChatOllama  # Usa um modelo executado pelo Ollama.
from langsmith import tracing_context  # Controla o rastreamento desta execução.

# Mapeia campos solicitados pelo modelo para campos aceitos por cada ferramenta.
# O número da issue permite montar o link, e o objeto commit contém a mensagem.
CAMPOS_EQUIVALENTES = {"list_issues": {"html_url": "number"}, "list_commits": {"title": "commit"}}

# Orienta o agente a chamar ferramentas e responder com os dados que elas retornam.
SYSTEM_PROMPT = """Você consulta o GitHub com ferramentas e responde em português.
Use as descrições das ferramentas disponíveis para escolher as que atendem à pergunta.
Para consultar dados atuais, faça a chamada da ferramenta antes de responder.

Escolha a primeira ferramenta pelo que o usuário informou:
1. Nome completo de uma pessoa: search_users com o nome. Para buscar os repositórios
   dessa pessoa, faça uma segunda chamada a search_repositories com user:LOGIN,
   substituindo LOGIN pelo campo login obtido na primeira resposta.
2. Login do perfil, organização ou tema: search_repositories. Use user:LOGIN,
   org:NOME ou language:NOME conforme a pergunta.
3. Issues de um repositório: list_issues, com owner e repo separados. Para uma
   listagem simples, passe apenas owner, repo, state e perPage.
   Se houver apenas o número da issue, use https://github.com/OWNER/REPO/issues/NUMERO.
4. Commits de um repositório: list_commits, com owner e repo separados.
   Para o mais recente, use perPage=1. Reserve since para datas explícitas.
   O título de um commit é a primeira linha de commit.message.

Exemplo: para "repositórios de Maria Silva", primeiro chame search_users com
query="Maria Silva in:fullname". Se o resultado trouxer login "mariasilva",
chame search_repositories com query="user:mariasilva".

Quando a ferramenta aceitar perPage, use a quantidade pedida ou 5 por padrão.
Peça esclarecimento se faltarem dados para consultar.
Se uma ferramenta indicar um argumento inválido, corrija os argumentos e tente novamente.
Ao listar resultados, use uma linha por item com o nome ou título e o link correspondente.
Use os dados do GitHub e inclua outros detalhes quando solicitados."""

# Intercepta a chamada depois que o agente escolhe a ferramenta e antes de enviá-la ao MCP.
async def ajustar_argumentos(chamada, executar):
    # Trabalha com uma cópia dos argumentos recebidos do modelo.
    argumentos = chamada.args.copy()
    equivalentes = CAMPOS_EQUIVALENTES.get(chamada.name)
    campos = argumentos.get("fields")
    # Aplica os mapeamentos a listas de nomes de campos e remove duplicatas.
    if equivalentes and isinstance(campos, list) and all(isinstance(campo, str) for campo in campos):
        argumentos["fields"] = list(dict.fromkeys(equivalentes.get(campo, campo) for campo in campos))
    # Remove since="now" de list_commits e usa perPage=1 se o modelo deixou a quantidade em aberto.
    if chamada.name == "list_commits" and argumentos.get("since") == "now":
        argumentos.pop("since")
        argumentos.setdefault("perPage", 1)
    # Para list_issues, usa cinco resultados por página quando o modelo omite a quantidade.
    if chamada.name == "list_issues" and "perPage" not in argumentos:
        argumentos.setdefault("perPage", 5)
    # Envia a chamada com os argumentos ajustados e aguarda a resposta da ferramenta.
    return await executar(chamada.override(args=argumentos))

# Função principal que configura o cliente, carrega ferramentas e envia a pergunta ao agente.
async def main(pergunta: str) -> None:
    # Carrega o .env ao lado do script e lê GITHUB_TOKEN do ambiente.
    load_dotenv(Path(__file__).with_name(".env"))
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Defina GITHUB_TOKEN no arquivo .env ao lado do script.")

    # Configura o cliente para usar todos os grupos em modo somente leitura.
    client = MultiServerMCPClient(
        {
            "github": {
                "transport": "streamable_http",
                "url": "https://api.githubcopilot.com/mcp/x/all/readonly",
                "headers": {"Authorization": f"Bearer {token}"},
            },
        },
        # Registra o interceptor que ajusta os argumentos antes de cada chamada MCP.
        tool_interceptors=[ajustar_argumentos],
    )

    # Consulta o servidor a cada execução para obter as ferramentas disponíveis à conexão.
    ferramentas = await client.get_tools()
    if not ferramentas:
        raise SystemExit("O servidor MCP não disponibilizou ferramentas de consulta.")
    for ferramenta in ferramentas:
        # Converte ToolException em uma mensagem de erro que o modelo pode ler.
        ferramenta.handle_tool_error = True

    # Monta um catálogo com o nome e a descrição de cada ferramenta descoberta.
    catalogo = "\n".join(f"- {tool.name}: {tool.description}" for tool in ferramentas)
    # Mantém a busca usada na consulta de exemplo disponível quando o servidor a oferece.
    ferramentas_fixas = [tool.name for tool in ferramentas if tool.name == "search_repositories"]
    # Antes de cada chamada ao modelo do agente, o seletor usa o Qwen para escolher até cinco ferramentas.
    seletor = LLMToolSelectorMiddleware(
        always_include=ferramentas_fixas,
        max_tools=5 - len(ferramentas_fixas),
        system_prompt=(
            "Selecione no catálogo as ferramentas necessárias para responder à pergunta. "
            "Inclua as ferramentas de cada etapa se a pergunta exigir mais de uma consulta.\n\n"
            f"Catálogo do GitHub MCP:\n{catalogo}"
        ),
    )
    # Registra todas as ferramentas no agente e usa o seletor para limitar as opções de cada etapa.
    agent = create_agent(
        model=ChatOllama(model="qwen2.5:3b", temperature=0, num_ctx=16384),
        tools=ferramentas,
        middleware=[seletor],
        system_prompt=SYSTEM_PROMPT,
    )

    # Envia a pergunta e aguarda a resposta do agente com o rastreamento desativado.
    with tracing_context(enabled=False):
        resposta = await agent.ainvoke(
            {"messages": [{"role": "user", "content": pergunta}]}
        )

    # Exibe a resposta final, independentemente da ferramenta escolhida.
    texto = resposta["messages"][-1].text.strip()
    if not texto:
        raise SystemExit("O modelo não retornou uma resposta. Tente reformular a pergunta.")
    print(texto)

# Executa a função principal se o script for chamado diretamente.
if __name__ == "__main__":
    # Lê a pergunta do terminal ou usa a busca de exemplo.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pergunta",
        nargs="?",
        default="Liste 5 repositórios da organização langchain-ai.",
        help="Pergunta em linguagem natural sobre informações do GitHub.",
    )
    # Inicia a função assíncrona que consulta o servidor MCP.
    asyncio.run(main(parser.parse_args().pergunta))
