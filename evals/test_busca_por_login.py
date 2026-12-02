"""Avalia a seleção da ferramenta de busca por login com o Qwen local."""

import asyncio
import io
import os
import re
import unittest
from contextlib import redirect_stdout
from unittest.mock import AsyncMock, patch

from langchain.tools import tool

import agent


class BuscaPorLoginEval(unittest.IsolatedAsyncioTestCase):
    async def test_login_consulta_repositorios_diretamente(self):
        chamadas = []
        login = "addyosmani"
        repositorios = [
            {
                "name": nome,
                "full_name": f"{login}/{nome}",
                "html_url": f"https://github.com/{login}/{nome}",
            }
            for nome in ("guia-python", "exemplos-cli", "notas-mcp")
        ]

        @tool
        async def search_users(query: str, perPage: int = 5) -> dict:
            """Search GitHub users by login or full name. Use in:fullname for a full name."""
            chamadas.append(("search_users", query))
            items = [{"login": login, "name": "Addy Osmani"}] if query.casefold() == "addy osmani in:fullname" else []
            return {"total_count": len(items), "items": items[:perPage]}

        @tool
        async def search_repositories(query: str, perPage: int = 5) -> dict:
            """Search GitHub repositories. Use user:LOGIN to filter by the owner's GitHub login."""
            chamadas.append(("search_repositories", query, perPage))
            items = repositorios if query == f"user:{login}" else []
            return {"total_count": len(items), "items": items[:perPage]}

        @tool
        async def list_issues(owner: str, repo: str) -> list:
            """List issues for the specified GitHub repository."""
            chamadas.append(("list_issues", owner, repo))
            return []

        @tool
        async def list_commits(owner: str, repo: str) -> list:
            """List commits for the specified GitHub repository."""
            chamadas.append(("list_commits", owner, repo))
            return []

        ferramentas = [search_users, search_repositories, list_issues, list_commits]
        saida = io.StringIO()
        with (
            patch.object(agent, "load_dotenv"),
            patch.dict(os.environ, {"GITHUB_TOKEN": "token-ficticio"}),
            patch.object(agent, "MultiServerMCPClient") as cliente,
            redirect_stdout(saida),
        ):
            cliente.return_value.get_tools = AsyncMock(return_value=ferramentas)
            try:
                pergunta = "Liste 3 repositórios do addyosmani"
                await asyncio.wait_for(agent.main(pergunta), timeout=120)
            except SystemExit as erro:
                self.fail(f"O agente encerrou com {erro}. Chamadas: {chamadas!r}")

        resposta = saida.getvalue()
        self.assertEqual(chamadas, [("search_repositories", f"user:{login}", 3)], f"Resposta do agente: {resposta!r}")
        links_encontrados = {
            link.rstrip(".") for link in re.findall(r"https://github\.com/[\w.-]+/[\w.-]+", resposta)
        }
        links_esperados = {repositorio["html_url"] for repositorio in repositorios}
        self.assertEqual(links_encontrados, links_esperados, f"Resposta do agente: {resposta!r}")
