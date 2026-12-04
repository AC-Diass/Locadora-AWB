# CinerIF 

Sistema web desenvolvido em Flask com persistência em arquivos JSON, autenticação de usuários, gerenciamento de sessões e *cookies*, upload de imagens, consumo de API externa e minijogos integrados (Quiz de Filmes e Batalha Naval).

## Alunos responsáveis
- Ana Carolina Dias
- Eduardo Pereira Antunes
- Guilherme Fernandes Liba

## Descrição do sistema
O **CinerIF** é uma aplicação web de locadora de filmes que permite aos usuários autenticados gerenciar um catálogo de filmes (criar, consultar com filtros, editar, excluir, alugar e devolver cópias), importar títulos a partir de um catálogo externo (API) e participar de um Quiz cinematográfico e de uma Batalha Naval contra o computador, acumulando pontos em um ranking geral. Todos os usuários autenticados podem visualizar os registros do catálogo, mas apenas o usuário responsável pelo cadastro pode editar ou excluir o respectivo filme.

## Tecnologias utilizadas
- **Backend:** Python 3 e Flask
- **Frontend:** HTML5, Jinja2 e Bootstrap 5 (com *templates* base e herança de blocos)
- **Persistência de dados:** Arquivos JSON (`data/usuarios.json`, `data/itens.json`, `data/perguntas.json`, `data/partidas_naval.json`)
- **API externa:** OMDb API (consulta e importação de filmes e pôsteres)
- **Testes:** `unittest` (módulo padrão do Python)

## Estrutura do projeto

├── app.py                  # Rotas e controle de fluxo da aplicação (Controller)
├── models.py               # Acesso, leitura e escrita nos arquivos JSON (Model)
├── jogos.py                # Regras do Quiz de Filmes e da Batalha Naval
├── testes.py               # Testes automatizados da aplicação
├── requirements.txt        # Dependências Python
├── start.sh                # Script para criar/ativar ambiente virtual e iniciar o servidor (Linux/macOS)
├── data/
│   ├── usuarios.json       # Dados dos usuários e pontuações
│   ├── itens.json          # Catálogo de filmes e controle de locações
│   ├── perguntas.json      # Banco de perguntas do Quiz
│   └── partidas_naval.json # Partidas salvas da Batalha Naval
├── static/
│   ├── logo.png            # Logotipo da aplicação
│   └── uploads/            # Fotos de perfil e capas enviadas via upload
└── templates/              # Páginas HTML com herança a partir de base.html (View)
```

## Instalação
1. Clone ou baixe o repositório do projeto.
2. No Linux ou macOS, você pode utilizar o script `start.sh`, que cria o ambiente virtual (`venv`), instala as dependências e inicia a aplicação automaticamente.
3. Manualmente (Linux/macOS/Windows):

python -m venv venv
# Ativar no Windows:
venv\Scripts\activate
# Ativar no Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt


## Execução
- **Com `start.sh` (Linux/macOS):**
```bash
./start.sh
```
- **Manualmente:**
```bash
python app.py
```

Após iniciar o servidor, abra no navegador: `http://127.0.0.1:5000`.

## Principais funcionalidades
- **Página inicial e catálogo global:** apresenta o nome e o logotipo do sistema, estrutura de navegação, pesquisa de filmes na API externa e importação de títulos para o catálogo da locadora (quando autenticado).
- **Gestão de usuários e sessões:** cadastro com foto de perfil e *hash* de senha, login com sessão Flask e opção *"Lembrar-me"* via *cookie*, edição de perfil, exclusão de conta (limpando dados vinculados) e logout.
- **CRUD e locação de filmes:** cadastro de novos filmes com upload de capa, consulta com filtro por título e gênero, edição e exclusão restritas ao autor do registro, além de aluguel e devolução com controle de cópias e locatários.
- **Quiz, Batalha Naval e Ranking:** quiz com 10 perguntas sorteadas (10 pontos por acerto), batalha naval 8x8 contra o computador (50 pontos por vitória) e ranking geral ordenado pela pontuação total.

## API externa utilizada
- **OMDb API (`https://www.omdbapi.com/`):** utilizada na rota principal (`/`) para pesquisar filmes por termo ou palavra-chave e exibir resultados (título, ano e pôster), permitindo ao usuário autenticado importar o filme diretamente para o catálogo da locadora.

## Informações para testar o sistema
- **Testes automatizados:** execute na raiz do projeto:
```bash
python -m unittest testes
```
- **Dados iniciais nos arquivos JSON:** a pasta `data/` já contém registros iniciais de exemplo em `usuarios.json` e `itens.json`, bem como 157 perguntas em `perguntas.json` para testar o quiz imediatamente.
- **Contas de exemplo:** caso utilize as contas pré-cadastradas em `data/usuarios.json` para demonstração, informe abaixo as credenciais definidas:
  - **E-mail:** `junior.bastos@email.com` | **Senha:** *junior*
  - **E-mail:** `kesya.marques@email.com` | **Senha:** *kesya*
- **Fluxos recomendados para teste manual:**
  1. Criar uma conta nova com upload de foto de perfil.
  2. Fazer login marcando *"Lembrar-me"*, fechar e reabrir o navegador para confirmar a manutenção da sessão via *cookie*.
  3. Cadastrar um novo filme com capa, filtrar no painel por título e gênero, editar e excluir o registro.
  4. Acessar com um segundo usuário e verificar que os botões de editar e excluir não aparecem para filmes cadastrados por outra pessoa.
  5. Alugar e devolver um filme, conferindo a atualização de cópias disponíveis e locatários.
  6. Jogar uma partida do Quiz e da Batalha Naval e verificar a pontuação no Ranking.