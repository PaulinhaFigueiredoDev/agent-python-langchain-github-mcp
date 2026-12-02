"""Avalia a busca de repositórios com o Ollama local e ferramentas simuladas."""

import asyncio
import io
import json
import os
import re
import unittest
from contextlib import redirect_stdout
from unittest.mock import AsyncMock, patch

from langchain.tools import tool

import agent


class BuscaRepositoriosEval(unittest.IsolatedAsyncioTestCase):
    async def avaliar_busca(self, pergunta, nome, login, chamadas_esperadas):
        chamadas = []
        nomes_repositorios = ("guia-python", "exemplos-cli", "notas-mcp")
        repositorios = [
            {
                "name": repositorio,
                "full_name": f"{login}/{repositorio}",
                "html_url": f"https://github.com/{login}/{repositorio}",
            }
            for repositorio in nomes_repositorios
        ]

        @tool
        async def search_users(query: str, perPage: int = 5) -> dict:
            """Search GitHub users by login or full name. Use in:fullname for a full name."""
            chamadas.append(("search_users", query))
            items = [{"login": login, "name": nome}] if query.casefold() == f"{nome} in:fullname".casefold() else []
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
                await asyncio.wait_for(agent.main(pergunta), timeout=120)
            except SystemExit as erro:
                self.fail(f"O agente encerrou com {erro}. Chamadas: {chamadas!r}")

        resposta = saida.getvalue()
        self.assertEqual(chamadas, chamadas_esperadas, f"Resposta do agente: {resposta!r}")

        links_encontrados = set(re.findall(r"https://github\.com/[\w.-]+/[\w.-]+", resposta))
        links_encontrados = {link.rstrip(".") for link in links_encontrados}
        links_esperados = {repositorio["html_url"] for repositorio in repositorios}
        self.assertEqual(links_encontrados, links_esperados, f"Resposta do agente: {resposta!r}")

    async def avaliar_busca_por_nome(self, pergunta, nome, login):
        await self.avaliar_busca(
            pergunta,
            nome=nome,
            login=login,
            chamadas_esperadas=[
                ("search_users", f"{nome} in:fullname"),
                ("search_repositories", f"user:{login}", 3),
            ],
        )

    async def test_nome_completo_consulta_perfil_antes_dos_repositorios(self):
        await self.avaliar_busca_por_nome(
            "Liste 3 repositórios do Addy Osmani",
            nome="Addy Osmani",
            login="addyosmani",
        )

    async def test_login_consulta_repositorios_diretamente(self):
        await self.avaliar_busca(
            "Liste 3 repositórios do addyosmani",
            nome="Addy Osmani",
            login="addyosmani",
            chamadas_esperadas=[("search_repositories", "user:addyosmani", 3)],
        )

    async def test_nome_completo_usa_o_login_retornado_pela_busca(self):
        await self.avaliar_busca_por_nome(
            "Liste 3 repositórios da Marina Duarte",
            nome="Marina Duarte",
            login="mosaico42",
        )

    async def test_paula_figueiredo_busca_por_nome_completo(self):
        await self.avaliar_busca_por_nome(
            "Liste 3 repositórios da Paula Figueiredo",
            nome="Paula Figueiredo",
            login="paulinhafigueiredodev",
        )

    async def test_afonso_pacifer_busca_por_nome_completo(self):
        await self.avaliar_busca_por_nome(
            "Liste 3 repositórios do Afonso Pacifer",
            nome="Afonso Pacifer",
            login="afonsopacifer",
        )


class ResolucaoDePerfilEval(unittest.IsolatedAsyncioTestCase):
    async def buscar_com_perfis(self, logins, *, interativo=False):
        search_users = AsyncMock()
        perfis = {"items": [{"login": login} for login in logins]}
        search_users.ainvoke.return_value = [{"type": "text", "text": json.dumps(perfis)}]
        search_repositories = AsyncMock()
        search_repositories.ainvoke.return_value = {
            "items": [{"name": "guia", "html_url": "https://github.com/conta-certa/guia"}]
        }
        texto = await agent.buscar_repositorios_por_nome(
            "addy osmani", 3, search_users, search_repositories, interativo=interativo
        )

        search_users.ainvoke.assert_awaited_once_with({"query": "addy osmani in:fullname"})
        return texto, search_repositories.ainvoke

    async def test_lista_os_logins_quando_ha_varios_perfis(self):
        texto, busca = await self.buscar_com_perfis(["primeira-conta", "segunda-conta"])
        busca.assert_not_awaited()
        self.assertIn("Qual login", texto)
        self.assertIn("@primeira-conta", texto)
        self.assertIn("@segunda-conta", texto)
        self.assertIn("Execute o agente novamente com o login", texto)

    async def test_informa_quando_o_mcp_nao_encontra_perfis(self):
        texto, busca = await self.buscar_com_perfis([])
        busca.assert_not_awaited()
        self.assertIn("Nenhum perfil encontrado", texto)

    async def test_escolhe_um_login_no_terminal_e_continua_a_busca(self):
        saida = io.StringIO()
        with patch("builtins.input", side_effect=["fora-da-lista", "@CONTA-CERTA"]) as entrada, redirect_stdout(saida):
            texto, busca = await self.buscar_com_perfis(["conta-certa", "outra-conta"], interativo=True)

        self.assertEqual(entrada.call_count, 2)
        self.assertIn("Qual login", saida.getvalue())
        self.assertIn("Escolha um dos logins listados", saida.getvalue())
        busca.assert_awaited_once_with({"query": "user:conta-certa", "perPage": 3})
        self.assertIn("https://github.com/conta-certa/guia", texto)

    async def test_enter_vazio_cancela_a_busca(self):
        with patch("builtins.input", return_value=""), redirect_stdout(io.StringIO()):
            texto, busca = await self.buscar_com_perfis(["conta-certa", "outra-conta"], interativo=True)

        busca.assert_not_awaited()
        self.assertEqual(texto, "Consulta cancelada.")
