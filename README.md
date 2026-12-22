# Codarefa — Gerenciador de tarefas para desenvolvedores

![Imagem da tela inicial do sistema](./assets/FotoCodarefa.png)

Aplicativo desktop desenvolvido em **Python**, com interface gráfica em **CustomTkinter** e persistência de dados em **SQLite**, criado com ChatGPT.

## Sobre o projeto

O Codarefa foi desenvolvido para auxiliar programadores na organização e no gerenciamento de tarefas relacionadas aos seus projetos de desenvolvimento de software.

A aplicação permite organizar atividades por projetos e categorias, acompanhar o andamento das tarefas e identificar prioridades, tudo em uma interface simples e intuitiva.

## Funcionalidades

### Gerenciamento de tarefas
- Criar, editar e excluir tarefas.
- Adicionar título e descrição às tarefas.
- Copiar o título e a descrição de uma tarefa para a área de transferência.
- Marcar e desmarcar tarefas como concluídas.
- Marcar tarefas como urgentes.

### Gerenciamento de projetos
- Criar, editar e excluir projetos.
- Associar cada tarefa a um projeto.
- Filtrar tarefas por projeto.
- Impedir a exclusão de projetos que ainda possuam tarefas vinculadas.

### Gerenciamento de categorias
- Criar, editar e excluir categorias.
- Escolher uma cor personalizada para cada categoria.
- Associar múltiplas categorias a uma mesma tarefa.
- Categorias iniciais: Frontend, Backend, Banco de Dados, Bug e Melhoria.

### Pesquisa e filtros
- Filtrar tarefas pendentes, urgentes e concluídas.
- Filtrar tarefas por categoria.
- Pesquisar tarefas pelo título ou pela descrição.

### Armazenamento
- Persistência local utilizando SQLite.
- Salvamento automático das alterações no banco de dados.
- Criação automática do projeto inicial "Meu projeto" na primeira execução.
- Migração de tarefas de um projeto para outro.

## Tecnologias utilizadas

- **Python:** linguagem de programação.
- **CustomTkinter:** desenvolvimento da interface gráfica.
- **SQLite:** armazenamento local dos dados.
- **PyInstaller:** geração do executável para Windows.
- **ChatGPT** para a escrita de todo o código.

## Como executar o projeto localmente

### Requisitos

- Python 3.10 ou superior.
- Dependências listadas em `requirements.txt`.

### Instalação das dependências

Na raiz do projeto, execute:

```bash
python -m pip install -r requirements.txt
```

### Inicialização

Execute o arquivo principal:

```bash
python main.py
```

No Windows, também é possível utilizar:

```bash
py main.py
```

O banco de dados `codarefa.db` será utilizado para armazenar as informações do aplicativo durante a execução local.

## Como gerar o executável (.exe)

O projeto pode ser empacotado com o PyInstaller, permitindo executar o Codarefa no Windows sem a necessidade de instalar Python na máquina de destino.

### 1. Instalar o PyInstaller

Na raiz do projeto, execute:

```bash
python -m pip install --upgrade pyinstaller
```

### 2. Gerar o executável

Execute o comando:

```bash
python -m PyInstaller --noconfirm --clean --onefile --windowed --name Codarefa --icon=assets/codarefa.ico --add-data "assets/codarefa.ico;assets" main.py
```

> O comando acima gera um executável independente do banco de dados pessoal do desenvolvedor. O SQLite cria o banco de dados do usuário na primeira execução.

### 3. Localizar o executável

Após a compilação, o arquivo estará disponível em:

```text
dist/Codarefa.exe
```

Basta copiar o arquivo `Codarefa.exe` para o local desejado e executá-lo.

### Observações

- A compilação do executável para Windows deve ser realizada em um ambiente Windows.
- Na versão empacotada, o banco de dados é armazenado em `%LOCALAPPDATA%\Codarefa\codarefa.db`.
- O primeiro carregamento do executável pode demorar um pouco mais devido à extração temporária das dependências.

## Banco de dados e backups

O Codarefa utiliza SQLite para armazenar localmente as tarefas, os projetos e as categorias.

Recomenda-se realizar backups periódicos do arquivo `codarefa.db` durante o desenvolvimento ou do banco localizado em `%LOCALAPPDATA%\Codarefa\` quando estiver utilizando o executável.

---

**Codarefa** — Organize suas tarefas. Concentre-se no desenvolvimento.