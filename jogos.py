import random
import uuid
import models

# ---------------- Quiz ----------------
QTD_PERGUNTAS = 10
PONTOS_POR_ACERTO = 10


def sortear_ids_perguntas():
    perguntas = models.carregar_perguntas()
    sorteadas = random.sample(perguntas, QTD_PERGUNTAS)
    ids = []
    for p in sorteadas:
        ids.append(p['id'])
    return ids


def buscar_pergunta(id_pergunta):
    for p in models.carregar_perguntas():
        if p['id'] == id_pergunta:
            return p
    return None


# ---------------- Batalha Naval ----------------
TAMANHO = 8
TAMANHOS_NAVIOS = [4, 3, 3, 2]
LETRAS = 'ABCDEFGH'


def sortear_navios():
    navios = []
    ocupadas = []
    for tamanho in TAMANHOS_NAVIOS:
        colocou = False
        while not colocou:
            horizontal = random.choice([True, False])
            if horizontal:
                linha = random.randint(0, TAMANHO - 1)
                coluna = random.randint(0, TAMANHO - tamanho)
            else:
                linha = random.randint(0, TAMANHO - tamanho)
                coluna = random.randint(0, TAMANHO - 1)

            celulas = []
            for i in range(tamanho):
                if horizontal:
                    celulas.append([linha, coluna + i])
                else:
                    celulas.append([linha + i, coluna])

            livre = True
            for celula in celulas:
                if celula in ocupadas:
                    livre = False

            if livre:
                navios.append(celulas)
                ocupadas = ocupadas + celulas
                colocou = True
    return navios


def criar_partida(user_id):
    nova_partida = {
        'id': str(uuid.uuid4()),
        'user_id': user_id,
        'navios_jogador': sortear_navios(),
        'navios_pc': sortear_navios(),
        'tiros_jogador': [],
        'tiros_pc': [],
        'status': 'jogando'
    }
    models.adicionar_partida(nova_partida)
    return nova_partida


def buscar_partida(id_partida):
    for partida in models.carregar_partidas():
        if str(partida.get('id')) == str(id_partida):
            return partida
    return None


def todos_afundados(navios, tiros):
    for navio in navios:
        for celula in navio:
            if celula not in tiros:
                return False
    return True


def navios_restantes(navios, tiros):
    quantos = 0
    for navio in navios:
        afundado = True
        for celula in navio:
            if celula not in tiros:
                afundado = False
        if not afundado:
            quantos += 1
    return quantos


def montar_tabuleiro(navios, tiros, mostrar_navios):
    tabuleiro = []
    for l in range(TAMANHO):
        linha = []
        for c in range(TAMANHO):
            tem_navio = False
            for navio in navios:
                if [l, c] in navio:
                    tem_navio = True

            if [l, c] in tiros:
                if tem_navio:
                    linha.append('acerto')
                else:
                    linha.append('erro')
            elif tem_navio and mostrar_navios:
                linha.append('navio')
            else:
                linha.append('agua')
        tabuleiro.append(linha)
    return tabuleiro


def atirar(partida, l, c):
    if partida['status'] != 'jogando':
        return 'A partida já terminou.'
    if l < 0 or l >= TAMANHO or c < 0 or c >= TAMANHO:
        return 'Posição inválida.'
    if [l, c] in partida['tiros_jogador']:
        return 'Você já atirou nessa posição!'

    partida['tiros_jogador'].append([l, c])
    mensagem = 'Água!'
    for navio in partida['navios_pc']:
        if [l, c] in navio:
            mensagem = 'Você acertou um navio!'

    if todos_afundados(partida['navios_pc'], partida['tiros_jogador']):
        partida['status'] = 'vitoria'
        models.atualizar_partida(partida)
        models.registrar_resultado_naval(partida['user_id'], True)
        return 'Você afundou todos os navios. Parabéns, você venceu!'

    while True:
        l2 = random.randint(0, TAMANHO - 1)
        c2 = random.randint(0, TAMANHO - 1)
        if [l2, c2] not in partida['tiros_pc']:
            break
    partida['tiros_pc'].append([l2, c2])
    mensagem += ' O computador atirou em ' + LETRAS[c2] + str(l2 + 1) + '.'

    if todos_afundados(partida['navios_jogador'], partida['tiros_pc']):
        partida['status'] = 'derrota'
        models.registrar_resultado_naval(partida['user_id'], False)
        mensagem += ' Toda a sua frota foi afundada. Você perdeu.'

    models.atualizar_partida(partida)
    return mensagem
