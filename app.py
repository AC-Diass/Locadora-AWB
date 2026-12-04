import json
import os
import random
import urllib.parse
import urllib.request
import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, session, flash, make_response
from models import (
    carregar_usuarios, adicionar_usuario, atualizar_usuario, eliminar_usuario,
    carregar_itens, adicionar_item, atualizar_item, eliminar_item,
    sincronizar_locatario_usuario, limpar_dados_usuario_nos_itens,
    carregar_partidas, eliminar_partida, eliminar_partidas_usuario, somar_pontos_quiz
)
import jogos

app = Flask(__name__)
app.secret_key = '2077'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'static'), exist_ok=True)


def obter_catalogo_api_externa(termo_pesquisa):
    if not termo_pesquisa:
        palavras_chaves = ["action", "love", "hero", "star", "night", "space", "life", "world", "king", "man"]
        termo_pesquisa = random.choice(palavras_chaves)

    url = f"https://www.omdbapi.com/?s={urllib.parse.quote(termo_pesquisa)}&apikey=trilogy"
    try:
        resposta = urllib.request.urlopen(url, timeout=5)
        if resposta.status == 200:
            dados = resposta.read().decode('utf-8')
            resultado = json.loads(dados)
            if resultado.get('Response') == 'True':
                return resultado.get('Search', [])
    except Exception:
        pass
    return []


def restaurar_sessao_por_cookie():
    if 'user_id' not in session:
        cookie_user_id = request.cookies.get('lembrar_user_id')
        if cookie_user_id:
            usuarios = carregar_usuarios()
            for u in usuarios:
                if str(u.get('id')) == str(cookie_user_id):
                    session['user_id'] = u.get('id')
                    session['user_name'] = u.get('nome')
                    session['user_foto'] = u.get('foto') or 'default.png'


@app.before_request
def antes_de_cada_requisicao():
    restaurar_sessao_por_cookie()


@app.route('/')
def index():
    termo_busca = request.args.get('busca', '')
    catalogo_filmes = obter_catalogo_api_externa(termo_busca)
    return render_template('index.html', catalogo_filmes=catalogo_filmes, termo_busca=termo_busca)


@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '').strip()

        if not nome or not email or not senha:
            flash('Campo obrigatório não preenchido.', 'danger')
            return redirect(url_for('registro'))

        foto = request.files.get('foto')
        nome_foto = 'default.png'
        if foto and foto.filename != '':
            nome_foto = f"{uuid.uuid4()}_{foto.filename}"
            foto.save(os.path.join(app.config['UPLOAD_FOLDER'], nome_foto))

        usuarios = carregar_usuarios()
        email_duplicado = False
        for u in usuarios:
            if str(u.get('email', '')).strip().lower() == email:
                email_duplicado = True

        if email_duplicado:
            flash('E-mail já registrado!', 'danger')
            return redirect(url_for('registro'))

        novo_u = {
            'id': str(uuid.uuid4()),
            'nome': nome,
            'email': email,
            'senha': generate_password_hash(senha),
            'foto': nome_foto,
            'quiz_pontos': 0,
            'quiz_partidas': 0,
            'naval_vitorias': 0,
            'naval_derrotas': 0
        }
        adicionar_usuario(novo_u)
        flash('Cadastro realizado com sucesso!', 'success')
        return redirect(url_for('login'))

    return render_template('registro.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '').strip()
        lembrar = request.form.get('lembrar_me')

        if not email or not senha:
            flash('Campo obrigatório não preenchido.', 'danger')
            return redirect(url_for('login'))

        usuarios = carregar_usuarios()
        utilizador_encontrado = {}
        for u in usuarios:
            email_salvo = str(u.get('email', '')).strip().lower()
            senha_salva = str(u.get('senha', '')).strip()
            if email_salvo == email and check_password_hash(senha_salva, senha):
                utilizador_encontrado = u

        if utilizador_encontrado:
            session['user_id'] = utilizador_encontrado.get('id')
            session['user_name'] = utilizador_encontrado.get('nome')
            session['user_foto'] = utilizador_encontrado.get('foto') or 'default.png'
            flash('Login efetuado com sucesso!', 'success')

            resposta = make_response(redirect(url_for('painel')))
            if lembrar:
                resposta.set_cookie('lembrar_user_id', utilizador_encontrado.get('id'), max_age=60 * 60 * 24 * 7)
            else:
                resposta.delete_cookie('lembrar_user_id')
            return resposta

        flash('Usuário ou senha inválidos', 'danger')
        return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Sessão encerrada com sucesso.', 'info')
    resposta = make_response(redirect(url_for('index')))
    resposta.delete_cookie('lembrar_user_id')
    return resposta


@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if 'user_id' not in session:
        flash('Operação não permitida. Faça login primeiro.', 'danger')
        return redirect(url_for('login'))

    usuarios = carregar_usuarios()
    usuario_atual = {}
    for u in usuarios:
        if str(u.get('id')) == str(session['user_id']):
            usuario_atual = u

    if not usuario_atual:
        session.clear()
        return redirect(url_for('login'))

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = usuario_atual.get('email', '')
        senha = request.form.get('senha', '').strip()

        if not nome or not email:
            flash('Campo obrigatório não preenchido.', 'danger')
            return redirect(url_for('perfil'))

        nova_foto = usuario_atual.get('foto') or 'default.png'
        foto = request.files.get('foto')
        if foto and foto.filename != '':
            nova_foto = f"{uuid.uuid4()}_{foto.filename}"
            foto.save(os.path.join(app.config['UPLOAD_FOLDER'], nova_foto))

        dados_atualizados = {
            'nome': nome,
            'email': email,
            'foto': nova_foto
        }
        if senha != '':
            dados_atualizados['senha'] = generate_password_hash(senha)

        atualizar_usuario(session['user_id'], dados_atualizados)
        sincronizar_locatario_usuario(session['user_id'], nome, nova_foto)
        session['user_name'] = nome
        session['user_foto'] = nova_foto
        flash('Alteração realizada com sucesso!', 'success')
        return redirect(url_for('perfil'))

    return render_template('perfil.html', usuario=usuario_atual)


@app.route('/perfil/excluir', methods=['POST'])
def excluir_perfil():
    if 'user_id' not in session:
        flash('Operação não permitida.', 'danger')
        return redirect(url_for('login'))

    user_id_atual = session['user_id']
    eliminar_usuario(user_id_atual)
    limpar_dados_usuario_nos_itens(user_id_atual)
    eliminar_partidas_usuario(user_id_atual)
    session.clear()
    flash('Registro excluído com sucesso.', 'info')
    resposta = make_response(redirect(url_for('index')))
    resposta.delete_cookie('lembrar_user_id')
    return resposta


@app.route('/painel')
def painel():
    if 'user_id' not in session:
        flash('Operação não permitida. Faça login primeiro.', 'danger')
        return redirect(url_for('login'))

    termo = request.args.get('q', '').lower().strip()
    categoria = request.args.get('categoria', '').strip()

    itens = carregar_itens()
    itens_filtrados = []
    for i in itens:
        condicao_termo = termo in i.get('titulo', '').lower() if termo else True
        condicao_cat = i.get('categoria', '').strip().lower() == categoria.lower() if categoria else True
        if condicao_termo and condicao_cat:
            itens_filtrados.append(i)

    return render_template('painel.html', itens=itens_filtrados, termo=termo, categoria=categoria)


@app.route('/item/novo', methods=['GET', 'POST'])
def criar_item():
    if 'user_id' not in session:
        flash('Precisa estar logado para adicionar filmes ao catálogo.', 'danger')
        return redirect(url_for('login'))

    if request.method == 'POST':
        titulo = request.form.get('titulo', '').strip()
        categoria = request.form.get('categoria', '').strip()
        descricao = request.form.get('descricao', '').strip()

        if not titulo or not categoria:
            flash('Campo obrigatório não preenchido.', 'danger')
            return redirect(url_for('criar_item'))

        preco = max(0.0, float(request.form.get('preco', 0.0)))
        copias = max(1, int(request.form.get('copias', 1)))

        imagem = request.files.get('imagem')
        nome_imagem = ''
        if imagem and imagem.filename != '':
            nome_imagem = f"{uuid.uuid4()}_{imagem.filename}"
            imagem.save(os.path.join(app.config['UPLOAD_FOLDER'], nome_imagem))

        novo_item = {
            'id': str(uuid.uuid4()),
            'titulo': titulo,
            'categoria': categoria,
            'descricao': descricao,
            'preco': preco,
            'copias': copias,
            'imagem': nome_imagem,
            'poster_api': '',
            'user_id': session['user_id'],
            'autor_nome': session['user_name'],
            'locatarios': []
        }
        adicionar_item(novo_item)
        flash('Filme cadastrado com sucesso!', 'success')
        return redirect(url_for('painel'))

    return render_template('formulario.html', acao='Cadastrar', item={})


@app.route('/item/importar_api', methods=['POST'])
def importar_api():
    if 'user_id' not in session:
        flash('Faça login para adicionar filmes ao catálogo.', 'danger')
        return redirect(url_for('login'))

    titulo = request.form.get('titulo')
    ano = request.form.get('ano')
    poster = request.form.get('poster')

    titulo_formatado = f"{titulo} ({ano})"

    itens_existentes = carregar_itens()
    filme_duplicado = False

    for item in itens_existentes:
        if item.get('titulo') == titulo_formatado:
            filme_duplicado = True

    if filme_duplicado:
        flash(f"O filme '{titulo_formatado}' já faz parte do catálogo da locadora!", 'warning')
        return redirect(url_for('index'))

    novo_item = {
        'id': str(uuid.uuid4()),
        'titulo': titulo_formatado,
        'categoria': 'Aventura',
        'descricao': "Filme importado automaticamente do catálogo global da OMDb.",
        'preco': 7.50,
        'copias': 3,
        'imagem': '',
        'poster_api': poster,
        'user_id': session['user_id'],
        'autor_nome': session['user_name'],
        'locatarios': []
    }
    adicionar_item(novo_item)
    flash(f"Filme '{titulo}' importado com sucesso para a locadora!", 'success')
    return redirect(url_for('painel'))


@app.route('/item/editar/<id_item>', methods=['GET', 'POST'])
def editar_item(id_item):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    itens = carregar_itens()
    item_encontrado = {}
    for i in itens:
        if str(i.get('id')) == str(id_item):
            item_encontrado = i

    if not item_encontrado or str(item_encontrado.get('user_id')) != str(session['user_id']):
        flash('Operação não permitida.', 'danger')
        return redirect(url_for('painel'))

    if request.method == 'POST':
        titulo = request.form.get('titulo', '').strip()
        categoria = request.form.get('categoria', '').strip()
        if not titulo or not categoria:
            flash('Campo obrigatório não preenchido.', 'danger')
            return redirect(url_for('editar_item', id_item=id_item))

        item_encontrado['titulo'] = titulo
        item_encontrado['categoria'] = categoria
        item_encontrado['descricao'] = request.form.get('descricao', '').strip()
        item_encontrado['preco'] = max(0.0, float(request.form.get('preco', 0.0)))
        item_encontrado['copias'] = max(1, int(request.form.get('copias', 1)))

        imagem = request.files.get('imagem')
        if imagem and imagem.filename != '':
            nome_imagem = f"{uuid.uuid4()}_{imagem.filename}"
            imagem.save(os.path.join(app.config['UPLOAD_FOLDER'], nome_imagem))
            item_encontrado['imagem'] = nome_imagem

        atualizar_item(id_item, item_encontrado)
        flash('Alteração realizada com sucesso!', 'success')
        return redirect(url_for('painel'))

    return render_template('formulario.html', acao='Editar', item=item_encontrado)


@app.route('/item/alugar/<id_item>', methods=['POST'])
def alugar_item(id_item):
    if 'user_id' not in session:
        flash('Faça login para alugar filmes.', 'danger')
        return redirect(url_for('login'))

    itens = carregar_itens()
    for item in itens:
        if str(item.get('id')) == str(id_item):
            ja_possui_locacao = False
            for loc in item.get('locatarios', []):
                if str(loc.get('id')) == str(session['user_id']):
                    ja_possui_locacao = True

            if ja_possui_locacao:
                flash('Você já possui uma locação ativa deste filme.', 'warning')
            elif item.get('copias', 1) > 0:
                item['copias'] -= 1

                if 'locatarios' not in item:
                    item['locatarios'] = []

                novo_locatario = {
                    'id': session['user_id'],
                    'nome': session['user_name'],
                    'foto': session.get('user_foto') or 'default.png'
                }
                item['locatarios'].append(novo_locatario)

                atualizar_item(id_item, item)
                flash("Filme alugado com sucesso!", 'success')
            else:
                flash('Não há cópias disponíveis no momento.', 'warning')

    return redirect(url_for('painel'))


@app.route('/item/devolver/<id_item>', methods=['POST'])
def devolver_item(id_item):
    if 'user_id' not in session:
        flash('Faça login para realizar esta operação.', 'danger')
        return redirect(url_for('login'))

    itens = carregar_itens()
    for item in itens:
        if str(item.get('id')) == str(id_item):
            locatarios = item.get('locatarios', [])

            encontrou = False
            novos_locatarios = []
            for loc in locatarios:
                if str(loc.get('id')) == str(session['user_id']) and not encontrou:
                    encontrou = True
                else:
                    novos_locatarios.append(loc)

            if encontrou:
                item['copias'] += 1
                item['locatarios'] = novos_locatarios
                atualizar_item(id_item, item)
                flash("Filme devolvido com sucesso!", 'info')
            else:
                flash('Operação não permitida.', 'danger')

    return redirect(url_for('painel'))


@app.route('/item/excluir/<id_item>', methods=['POST'])
def excluir_item(id_item):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    itens = carregar_itens()
    item_encontrado = {}
    for i in itens:
        if str(i.get('id')) == str(id_item):
            item_encontrado = i

    if item_encontrado and str(item_encontrado.get('user_id')) == str(session['user_id']):
        eliminar_item(id_item)
        flash('Registro excluído com sucesso.', 'success')
    else:
        flash('Operação não permitida.', 'danger')

    return redirect(url_for('painel'))


@app.route('/ranking')
def ranking():
    if 'user_id' not in session:
        flash('Operação não permitida. Faça login primeiro.', 'danger')
        return redirect(url_for('login'))

    lista = []
    for u in carregar_usuarios():
        quiz_pontos = u.get('quiz_pontos', 0)
        vitorias = u.get('naval_vitorias', 0)
        lista.append({
            'nome': u.get('nome'),
            'foto': u.get('foto') or 'default.png',
            'quiz_pontos': quiz_pontos,
            'naval_vitorias': vitorias,
            'total': quiz_pontos + vitorias * 50
        })
    lista.sort(key=lambda x: x['total'], reverse=True)
    return render_template('ranking.html', lista=lista)


# ---------------- QUIZ ----------------
@app.route('/quiz')
def quiz_inicio():
    if 'user_id' not in session:
        flash('Operação não permitida. Faça login primeiro.', 'danger')
        return redirect(url_for('login'))

    usuario_atual = {}
    for u in carregar_usuarios():
        if str(u.get('id')) == str(session['user_id']):
            usuario_atual = u
    return render_template('quiz_inicio.html', usuario=usuario_atual)


@app.route('/quiz/iniciar', methods=['POST'])
def quiz_iniciar():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    session['quiz'] = {
        'ids': jogos.sortear_ids_perguntas(),
        'atual': 0,
        'acertos': 0,
        'salvo': False
    }
    return redirect(url_for('quiz_pergunta'))


@app.route('/quiz/pergunta')
def quiz_pergunta():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    quiz = session.get('quiz')
    if not quiz:
        return redirect(url_for('quiz_inicio'))
    if quiz['atual'] >= len(quiz['ids']):
        return redirect(url_for('quiz_resultado'))

    pergunta = jogos.buscar_pergunta(quiz['ids'][quiz['atual']])
    return render_template('quiz_pergunta.html', pergunta=pergunta,
                           numero=quiz['atual'] + 1, total=len(quiz['ids']))


@app.route('/quiz/responder', methods=['POST'])
def quiz_responder():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    quiz = session.get('quiz')
    if not quiz or quiz['atual'] >= len(quiz['ids']):
        return redirect(url_for('quiz_inicio'))

    if request.form.get('numero') != str(quiz['atual'] + 1):
        return redirect(url_for('quiz_pergunta'))

    escolha = request.form.get('opcao')
    if escolha is None:
        flash('Escolha uma alternativa.', 'warning')
        return redirect(url_for('quiz_pergunta'))

    pergunta = jogos.buscar_pergunta(quiz['ids'][quiz['atual']])
    acertou = int(escolha) == pergunta['resposta']
    if acertou:
        quiz['acertos'] += 1
    quiz['atual'] += 1
    session['quiz'] = quiz
    return render_template('quiz_resposta.html', pergunta=pergunta, escolha=int(escolha), acertou=acertou)


@app.route('/quiz/resultado')
def quiz_resultado():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    quiz = session.get('quiz')
    if not quiz or quiz['atual'] < len(quiz['ids']):
        return redirect(url_for('quiz_inicio'))

    pontos = quiz['acertos'] * jogos.PONTOS_POR_ACERTO
    if not quiz['salvo']:
        somar_pontos_quiz(session['user_id'], pontos)
        quiz['salvo'] = True
        session['quiz'] = quiz
    return render_template('quiz_resultado.html', acertos=quiz['acertos'], total=len(quiz['ids']), pontos=pontos)


# ---------------- BATALHA NAVAL ----------------
def buscar_partida_do_usuario(id_partida):
    partida = jogos.buscar_partida(id_partida)
    if partida and str(partida.get('user_id')) == str(session['user_id']):
        return partida
    return None


@app.route('/naval')
def naval_lista():
    if 'user_id' not in session:
        flash('Operação não permitida. Faça login primeiro.', 'danger')
        return redirect(url_for('login'))

    minhas_partidas = []
    for p in carregar_partidas():
        if str(p.get('user_id')) == str(session['user_id']):
            minhas_partidas.append(p)
    return render_template('naval_lista.html', partidas=minhas_partidas)


@app.route('/naval/nova', methods=['POST'])
def naval_nova():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    partida = jogos.criar_partida(session['user_id'])
    return redirect(url_for('naval_jogo', id_partida=partida['id']))


@app.route('/naval/<id_partida>')
def naval_jogo(id_partida):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    partida = buscar_partida_do_usuario(id_partida)
    if not partida:
        flash('Operação não permitida.', 'danger')
        return redirect(url_for('naval_lista'))

    radar = jogos.montar_tabuleiro(partida['navios_pc'], partida['tiros_jogador'], False)
    frota = jogos.montar_tabuleiro(partida['navios_jogador'], partida['tiros_pc'], True)
    restantes = jogos.navios_restantes(partida['navios_pc'], partida['tiros_jogador'])
    return render_template('naval_jogo.html', partida=partida, radar=radar, frota=frota,
                           restantes=restantes, letras=jogos.LETRAS)


@app.route('/naval/<id_partida>/atirar', methods=['POST'])
def naval_atirar(id_partida):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    partida = buscar_partida_do_usuario(id_partida)
    if not partida:
        flash('Operação não permitida.', 'danger')
        return redirect(url_for('naval_lista'))

    try:
        linha = int(request.form.get('l'))
        coluna = int(request.form.get('c'))
    except (TypeError, ValueError):
        flash('Posição inválida.', 'danger')
        return redirect(url_for('naval_jogo', id_partida=id_partida))

    mensagem = jogos.atirar(partida, linha, coluna)
    flash(mensagem, 'info')
    return redirect(url_for('naval_jogo', id_partida=id_partida))


@app.route('/naval/<id_partida>/excluir', methods=['POST'])
def naval_excluir(id_partida):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if buscar_partida_do_usuario(id_partida):
        eliminar_partida(id_partida)
        flash('Registro excluído com sucesso.', 'success')
    else:
        flash('Operação não permitida.', 'danger')
    return redirect(url_for('naval_lista'))


if __name__ == '__main__':
    app.run(debug=True)
