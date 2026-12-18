# Codarefa — Lista de tarefas para programadores

Aplicativo desktop simples feito em Python + CustomTkinter, com persistência local em SQLite.

## Funcionalidades

- Criar, editar e excluir tarefas.
- Copiar o título e a descrição de uma tarefa para a área de transferência.
- Criar, editar e excluir projetos e associar cada tarefa a um projeto.
- Filtrar tarefas por projeto.
- Marcar e desmarcar tarefas como concluídas.
- Adicionar vários marcadores em cada tarefa.
- Criar, editar e excluir categorias e escolher a cor de cada uma.
- Categorias iniciais: Frontend, Backend, Banco de Dados, Bug e Melhoria.
- Filtrar por tarefas pendentes, concluídas ou por categoria.
- Pesquisar pelo título e pela descrição.
- Salvar os dados automaticamente no arquivo `dev_tasks.db`.
- Na primeira execução, criar o projeto inicial "Meu projeto"; tarefas existentes são associadas a ele durante a migração.
- Impedir a exclusão de projetos que ainda tenham tarefas.

## Como executar

Recomendado: Python 3.10 ou superior.

```bash
python -m venv .venv
```

Ative o ambiente virtual e instale a dependência:

```bash
# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

O banco `dev_tasks.db` é criado automaticamente na mesma pasta de `main.py`.
