# Agente Python para consultas ao GitHub via MCP

![Python 3.11](https://img.shields.io/badge/Python-3.11-23395B?style=flat-square&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-Orquestra%C3%A7%C3%A3o-225C56?style=flat-square)
![Ollama com Qwen2.5 3B](https://img.shields.io/badge/Ollama-Qwen2.5%203B-405482?style=flat-square)
![GitHub MCP somente leitura](https://img.shields.io/badge/GitHub%20MCP-Somente%20leitura-59467A?style=flat-square&logo=github&logoColor=white)
[![Licença MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-44546A?style=flat-square)](LICENSE)

> Agente Python que consulta repositórios, issues e commits do GitHub a partir de perguntas em linguagem natural no terminal. O LangChain coordena as consultas ao GitHub MCP em modo somente leitura, e o modelo `qwen2.5:3b` roda localmente com Ollama para responder em português.

## Índice

- [Fluxo de execução do agente](#fluxo-de-execução-do-agente)
- [Configuração no Windows](#configuração-no-windows)
- [Configuração no macOS ou Linux](#configuração-no-macos-ou-linux)
- [Como testar o agente](#como-testar-o-agente)
- [Como parar o agente e o Ollama](#como-parar-o-agente-e-o-ollama)

## Funcionalidades

- Descobre as ferramentas disponíveis no GitHub MCP a cada execução e disponibiliza até cinco por etapa para o modelo.
- Busca repositórios por nome de pessoas, organização ou linguagem.
- Consulta issues e commits de um repositório informado no formato `dono/repositorio`.
- Nas listagens, o prompt orienta o modelo (LLM) a apresentar os nomes ou títulos com os respectivos links.

## Fluxo de execução do agente

O exemplo **“Liste 3 repositórios do addyosmani.”** acompanha a descoberta das ferramentas do GitHub MCP, a busca com `search_repositories` e a montagem da resposta pelo modelo local. A legenda identifica o papel de cada componente pela cor.

[![Fluxo numerado da consulta ao GitHub MCP, com a saída real no terminal e a legenda dos componentes](docs/diagrama-atividades-github-mcp.png)](docs/diagrama-atividades-github-mcp.png)

<details>
<summary>Ler a saída do terminal em texto</summary>

Aqui estão três dos 185 repositórios do addyosmani:

1. **[agent-skills](https://github.com/addyosmani/agent-skills)**
   - Descrição: Produção-grade habilidades de engenharia de código para agentes de codificação de inteligência artificial.
2. **[critical](https://github.com/addyosmani/critical)**
   - Descrição: Extração e inline de CSS crítico em páginas HTML.
3. **[backbone-fundamentals](https://github.com/addyosmani/backbone-fundamentals)**
   - Descrição: Um livro Creative-Commons sobre Backbone.js para iniciantes e usuários avançados.

</details>

Para rodar a mesma consulta, veja [os comandos de teste para seu sistema](#outros-comandos-para-testar).

## Configuração no Windows

### 1. Baixe o projeto no Windows

Escolha um método. Se você já tem o Git instalado, pode usar o `git clone`.

**Opção A — Baixar o ZIP**

1. Na página do repositório, clique em **Code → Download ZIP**.
2. No Explorador de Arquivos, clique com o botão direito no ZIP e selecione **Extrair Tudo**.
3. Abra a pasta extraída que contém `agent.py`.
4. Digite `cmd` na barra de endereço dessa pasta e pressione **Enter**.

**Opção B — Usar o Git**

1. Abra o **Prompt de Comando**.
2. Rode estes comandos, um de cada vez.

   ```bat
   git clone https://github.com/PaulinhaFigueiredoDev/agent-python-langchain-github-mcp.git
   cd agent-python-langchain-github-mcp
   ```

### 2. Instale o Python e as bibliotecas no Windows

1. Instale o **Python Install Manager**. [Baixar Python para Windows](https://www.python.org/downloads/windows/)
2. Abra um novo Prompt de Comando na pasta que contém `agent.py`.
3. Rode `py install 3.11` e aguarde a instalação.
4. Rode `py -3.11 --version`. A tela deve mostrar `Python 3.11.x`, com um número no lugar de `x`.
5. Crie o ambiente virtual, a pasta que guarda as bibliotecas do projeto.

   ```bat
   py -3.11 -m venv .venv
   ```

6. Instale as bibliotecas e aguarde o Prompt de Comando ficar pronto para receber outro comando.

   ```bat
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

### 3. Inicie o Ollama e baixe o modelo no Windows

1. Baixe e execute o `OllamaSetup.exe`. O Ollama roda em segundo plano após a instalação. Você também pode abri-lo pelo menu **Iniciar**. [Ollama no Windows](https://docs.ollama.com/windows)
2. Abra um novo Prompt de Comando na pasta do projeto e rode `ollama list`. Se aparecer uma tabela, siga para o passo 4.
3. Se o comando mostrar um erro de conexão, rode `ollama serve`. Deixe essa janela aberta. Abra outro Prompt de Comando e rode `ollama list` novamente.
4. Se `qwen2.5:3b` ainda não aparecer na lista, rode o comando abaixo. Aguarde o download e confirme com `ollama list`.

   ```bat
   ollama pull qwen2.5:3b
   ```

### 4. Configure o token do GitHub no Windows

1. Entre na sua conta do GitHub e abra a página de criação de um token **Fine-grained**. [Criar token no GitHub](https://github.com/settings/personal-access-tokens/new)
2. Dê um nome ao token, defina a expiração e escolha o proprietário em **Resource owner**.
3. Para consultas públicas, escolha **Public repositories**. Para consultas privadas, selecione os repositórios desejados e habilite **Contents → Read-only** para commits e **Issues → Read-only** para issues. [Permissões de tokens Fine-grained](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)
4. Clique em **Generate token** e copie o valor exibido.
5. Abra o Prompt de Comando na pasta que contém `agent.py`. Rode estes comandos, um de cada vez, para copiar o [`example.env`](example.env) e abrir o `.env` no Bloco de Notas.

   ```bat
   copy example.env .env
   notepad .env
   ```

6. Localize a linha abaixo. Mantenha `GITHUB_TOKEN=` e cole o token no lugar de `seu_token_do_github`.

   ```dotenv
   GITHUB_TOKEN=seu_token_do_github
   ```

7. Pressione **Ctrl+S** para salvar. O Git já está configurado para ignorar o `.env`. [Como testar o agente](#como-testar-o-agente)

## Configuração no macOS ou Linux

### 1. Baixe o projeto no macOS ou Linux

Escolha um método. Se você já tem o Git instalado, pode usar o `git clone`.

**Opção A — Baixar o ZIP**

1. Na página do repositório, clique em **Code → Download ZIP**.
2. Extraia o ZIP e localize a pasta que contém `agent.py`.
3. Abra o Terminal. Digite `cd` seguido de um espaço e do caminho da pasta entre aspas. No Mac, você também pode arrastar a pasta do Finder para o Terminal depois de digitar `cd` e o espaço. Pressione **Enter**.

**Opção B — Usar o Git**

1. Abra o Terminal.
2. Rode estes comandos, um de cada vez.

   ```bash
   git clone https://github.com/PaulinhaFigueiredoDev/agent-python-langchain-github-mcp.git
   cd agent-python-langchain-github-mcp
   ```

### 2. Instale o Python e as bibliotecas no macOS ou Linux

1. No macOS, use o instalador do Python 3.11. No Linux, instale o Python 3.11 com suporte a `venv` pelo gerenciador de pacotes da sua distribuição. [Downloads oficiais do Python](https://www.python.org/downloads/)
2. Na pasta do projeto, rode `python3.11 --version`. A tela deve mostrar `Python 3.11.x`, com um número no lugar de `x`.
3. Crie o ambiente virtual, a pasta que guarda as bibliotecas do projeto.

   ```bash
   python3.11 -m venv .venv
   ```

4. Instale as bibliotecas e aguarde o Terminal ficar pronto para receber outro comando.

   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   ```

### 3. Inicie o Ollama e baixe o modelo no macOS ou Linux

1. Instale o Ollama para o seu sistema.
   - **macOS.** Abra o `.dmg` e arraste o Ollama para **Aplicativos**. Abra o aplicativo pelo Finder ou rode `open -a Ollama` no Terminal. [Ollama no macOS](https://docs.ollama.com/macos)
   - **Linux.** Siga as instruções de instalação da documentação. Se você configurou o Ollama como serviço, verifique se ele está em execução. [Ollama no Linux](https://docs.ollama.com/linux)
2. Rode `ollama list`. Se aparecer uma tabela, siga para o passo 4.
3. Se o comando mostrar um erro de conexão, rode `ollama serve`. Deixe essa janela aberta. Abra outro terminal e rode `ollama list` novamente.
4. Se `qwen2.5:3b` ainda não aparecer na lista, rode o comando abaixo. Aguarde o download e confirme com `ollama list`.

   ```bash
   ollama pull qwen2.5:3b
   ```

### 4. Configure o token do GitHub no macOS ou Linux

1. Entre na sua conta do GitHub e abra a página de criação de um token **Fine-grained**. [Criar token no GitHub](https://github.com/settings/personal-access-tokens/new)
2. Dê um nome ao token, defina a expiração e escolha o proprietário em **Resource owner**.
3. Para consultas públicas, escolha **Public repositories**. Para consultas privadas, selecione os repositórios desejados e habilite **Contents → Read-only** para commits e **Issues → Read-only** para issues. [Permissões de tokens Fine-grained](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)
4. Clique em **Generate token** e copie o valor exibido.
5. Na pasta que contém `agent.py`, rode este comando para copiar o [`example.env`](example.env).

   ```bash
   cp example.env .env
   ```

6. Abra o `.env` no seu editor de texto. Localize a linha abaixo. Mantenha `GITHUB_TOKEN=` e cole o token no lugar de `seu_token_do_github`.

   ```dotenv
   GITHUB_TOKEN=seu_token_do_github
   ```

7. Salve o arquivo. O Git já está configurado para ignorar o `.env`. [Como testar o agente](#como-testar-o-agente)

## Como testar o agente

1. Confirme que as dependências estão instaladas, que o token está no `.env` e que o Ollama está em execução.
2. Abra o terminal na pasta que contém `agent.py`.
3. Rode o comando do seu sistema em uma única linha.

   **Windows**

   ```bat
   .venv\Scripts\python.exe agent.py "Liste 5 repositórios da organização langchain-ai."
   ```

   **macOS e Linux**

   ```bash
   .venv/bin/python agent.py "Liste 5 repositórios da organização langchain-ai."
   ```

4. Aguarde a resposta. O agente deve listar cinco repositórios da organização `langchain-ai` com os respectivos links.

### Outros comandos para testar

Escolha um comando do seu sistema. Copie a linha inteira, cole no terminal e pressione **Enter**.

**Windows**

```bat
.venv\Scripts\python.exe agent.py "Liste 3 repositórios do addyosmani."
```

```bat
.venv\Scripts\python.exe agent.py "Liste os 5 repositórios da google com mais estrelas."
```

```bat
.venv\Scripts\python.exe agent.py "Liste 3 issues abertas de langchain-ai/langchain."
```

```bat
.venv\Scripts\python.exe agent.py "Qual foi o commit mais recente de langchain-ai/langchain?"
```

**macOS e Linux**

```bash
.venv/bin/python agent.py "Liste 3 repositórios do addyosmani."
```

```bash
.venv/bin/python agent.py "Liste os 5 repositórios da google com mais estrelas."
```

```bash
.venv/bin/python agent.py "Liste 3 issues abertas de langchain-ai/langchain."
```

```bash
.venv/bin/python agent.py "Qual foi o commit mais recente de langchain-ai/langchain?"
```

Se você executar o script sem passar uma pergunta, ele usa a consulta de exemplo sobre a organização `langchain-ai`.

## Como parar o agente e o Ollama

1. Se a consulta ainda estiver rodando, pressione **Ctrl+C** no terminal onde você executou `agent.py`. No Mac, use a tecla **Control**. Se o terminal já aceita comandos, siga para o passo 2.
2. Encerre o Ollama de acordo com a forma como você o iniciou.
   - **Com `ollama serve`.** Pressione **Ctrl+C** na janela em que rodou esse comando.
   - **Pelo aplicativo.** Clique no ícone do Ollama na barra de menus do Mac ou na bandeja do Windows e escolha **Sair (Quit)**.
   - **Como serviço do sistema no Linux.** Se você configurou o Ollama com `systemd`, rode `sudo systemctl stop ollama`.

## Licença

Distribuído sob a [licença MIT](LICENSE).
