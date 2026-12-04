import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
USUARIOS_PATH = os.path.join(DATA_DIR, 'usuarios.json')
ITENS_PATH = os.path.join(DATA_DIR, 'itens.json')
PERGUNTAS_PATH = os.path.join(DATA_DIR, 'perguntas.json')
PARTIDAS_PATH = os.path.join(DATA_DIR, 'partidas_naval.json')

os.makedirs(DATA_DIR, exist_ok=True)


def _ler_json(caminho):
    if not os.path.exists(caminho):
        return []
    with open(caminho, 'r', encoding='utf-8-sig') as arquivo:
        conteudo = arquivo.read().strip()
        if not conteudo:
            return []
        return json.loads(conteudo)


def _salvar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, 'w', encoding='utf-8') as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=4)


def carregar_usuarios():
    return _ler_json(USUARIOS_PATH)


def salvar_usuarios(usuarios):
    _salvar_json(USUARIOS_PATH, usuarios)


def adicionar_usuario(novo_usuario):
    usuarios = carregar_usuarios()
    usuarios.append(novo_usuario)
    salvar_usuarios(usuarios)


def atualizar_usuario(user_id, dados_atualizados):
    usuarios = carregar_usuarios()
    atualizado = False
    for u in usuarios:
        if str(u.get('id')) == str(user_id):
            for chave, valor in dados_atualizados.items():
                u[chave] = valor
            atualizado = True
    if atualizado:
        salvar_usuarios(usuarios)
    return atualizado


def eliminar_usuario(user_id):
    usuarios = carregar_usuarios()
    novos_usuarios = []
    for u in usuarios:
        if str(u.get('id')) != str(user_id):
            novos_usuarios.append(u)
    salvar_usuarios(novos_usuarios)


def carregar_itens():
    return _ler_json(ITENS_PATH)


def salvar_itens(itens):
    _salvar_json(ITENS_PATH, itens)


def adicionar_item(novo_item):
    itens = carregar_itens()
    itens.append(novo_item)
    salvar_itens(itens)


def atualizar_item(id_item, item_atualizado):
    itens = carregar_itens()
    atualizado = False
    for i, item in enumerate(itens):
        if str(item.get('id')) == str(id_item):
            itens[i] = item_atualizado
            atualizado = True
    if atualizado:
        salvar_itens(itens)
    return atualizado


def eliminar_item(id_item):
    itens = carregar_itens()
    novos_itens = []
    for item in itens:
        if str(item.get('id')) != str(id_item):
            novos_itens.append(item)
    salvar_itens(novos_itens)


def sincronizar_locatario_usuario(user_id, novo_nome, nova_foto):
    itens = carregar_itens()
    alterou = False
    for item in itens:
        locatarios = item.get('locatarios', [])
        for loc in locatarios:
            if str(loc.get('id')) == str(user_id):
                loc['nome'] = novo_nome
                loc['foto'] = nova_foto
                alterou = True
    if alterou:
        salvar_itens(itens)


def limpar_dados_usuario_nos_itens(user_id):
    itens = carregar_itens()
    itens_restantes = []
    for item in itens:
        if str(item.get('user_id')) != str(user_id):
            locatarios = item.get('locatarios', [])
            novos_locatarios = []
            removidos = 0
            for loc in locatarios:
                if str(loc.get('id')) == str(user_id):
                    removidos += 1
                else:
                    novos_locatarios.append(loc)
            if removidos > 0:
                item['copias'] = item.get('copias', 0) + removidos
            item['locatarios'] = novos_locatarios
            itens_restantes.append(item)
    salvar_itens(itens_restantes)


# ---------------- Quiz ----------------
def carregar_perguntas():
    return _ler_json(PERGUNTAS_PATH)


def somar_pontos_quiz(user_id, pontos):
    usuarios = carregar_usuarios()
    for u in usuarios:
        if str(u.get('id')) == str(user_id):
            u['quiz_pontos'] = u.get('quiz_pontos', 0) + pontos
            u['quiz_partidas'] = u.get('quiz_partidas', 0) + 1
    salvar_usuarios(usuarios)


# ---------------- Batalha Naval ----------------
def carregar_partidas():
    return _ler_json(PARTIDAS_PATH)


def salvar_partidas(partidas):
    _salvar_json(PARTIDAS_PATH, partidas)


def adicionar_partida(nova_partida):
    partidas = carregar_partidas()
    partidas.append(nova_partida)
    salvar_partidas(partidas)


def atualizar_partida(partida_atualizada):
    partidas = carregar_partidas()
    for i, partida in enumerate(partidas):
        if str(partida.get('id')) == str(partida_atualizada.get('id')):
            partidas[i] = partida_atualizada
    salvar_partidas(partidas)


def eliminar_partida(id_partida):
    partidas = carregar_partidas()
    novas_partidas = []
    for partida in partidas:
        if str(partida.get('id')) != str(id_partida):
            novas_partidas.append(partida)
    salvar_partidas(novas_partidas)


def eliminar_partidas_usuario(user_id):
    partidas = carregar_partidas()
    novas_partidas = []
    for partida in partidas:
        if str(partida.get('user_id')) != str(user_id):
            novas_partidas.append(partida)
    salvar_partidas(novas_partidas)


def registrar_resultado_naval(user_id, venceu):
    usuarios = carregar_usuarios()
    for u in usuarios:
        if str(u.get('id')) == str(user_id):
            if venceu:
                u['naval_vitorias'] = u.get('naval_vitorias', 0) + 1
            else:
                u['naval_derrotas'] = u.get('naval_derrotas', 0) + 1
    salvar_usuarios(usuarios)
