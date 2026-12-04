import os
import shutil
import tempfile
import unittest

import models
import jogos
import app as aplicacao


class TesteBase(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        shutil.copy(models.PERGUNTAS_PATH, self.pasta)
        self.originais = (models.USUARIOS_PATH, models.ITENS_PATH, models.PERGUNTAS_PATH, models.PARTIDAS_PATH)
        models.USUARIOS_PATH = os.path.join(self.pasta, 'usuarios.json')
        models.ITENS_PATH = os.path.join(self.pasta, 'itens.json')
        models.PERGUNTAS_PATH = os.path.join(self.pasta, 'perguntas.json')
        models.PARTIDAS_PATH = os.path.join(self.pasta, 'partidas_naval.json')
        aplicacao.app.config['TESTING'] = True
        aplicacao.obter_catalogo_api_externa = lambda termo: []
        self.cliente = aplicacao.app.test_client()

    def tearDown(self):
        (models.USUARIOS_PATH, models.ITENS_PATH, models.PERGUNTAS_PATH, models.PARTIDAS_PATH) = self.originais
        shutil.rmtree(self.pasta)

    def registrar(self, cliente=None, nome='Ana', email='ana@teste.com', senha='1234'):
        cliente = cliente or self.cliente
        cliente.post('/registro', data={'nome': nome, 'email': email, 'senha': senha})
        return cliente.post('/login', data={'email': email, 'senha': senha})

    def usuario(self, email='ana@teste.com'):
        for u in models.carregar_usuarios():
            if u['email'] == email:
                return u


class TesteUsuarios(TesteBase):
    def test_registro_login_e_senha_com_hash(self):
        resposta = self.registrar()
        self.assertEqual(resposta.status_code, 302)
        self.assertNotEqual(self.usuario()['senha'], '1234')
        outro = aplicacao.app.test_client()
        resposta = outro.post('/login', data={'email': 'ana@teste.com', 'senha': 'errada'})
        self.assertEqual(resposta.headers['Location'], '/login')

    def test_email_repetido(self):
        self.registrar()
        self.cliente.post('/registro', data={'nome': 'Outra', 'email': 'ana@teste.com', 'senha': 'abcd'})
        self.assertEqual(len(models.carregar_usuarios()), 1)

    def test_paginas_pedem_login(self):
        for rota in ['/painel', '/quiz', '/naval', '/ranking', '/perfil', '/item/novo']:
            self.assertEqual(self.cliente.get(rota).status_code, 302, rota)

    def test_paginas_abrem_logado(self):
        self.registrar()
        for rota in ['/', '/painel', '/item/novo', '/quiz', '/naval', '/ranking', '/perfil']:
            self.assertEqual(self.cliente.get(rota).status_code, 200, rota)


class TesteLocadora(TesteBase):
    def setUp(self):
        super().setUp()
        self.registrar()
        self.cliente.post('/item/novo', data={'titulo': 'Matrix', 'categoria': 'Ação', 'descricao': 'x',
                                               'preco': '5', 'copias': '1'})
        self.item = models.carregar_itens()[0]

    def test_alugar_e_devolver(self):
        self.cliente.post('/item/alugar/' + self.item['id'])
        item = models.carregar_itens()[0]
        self.assertEqual(item['copias'], 0)
        self.assertEqual(len(item['locatarios']), 1)
        self.cliente.post('/item/alugar/' + self.item['id'])  # nao pode alugar de novo
        self.assertEqual(len(models.carregar_itens()[0]['locatarios']), 1)
        self.cliente.post('/item/devolver/' + self.item['id'])
        self.assertEqual(models.carregar_itens()[0]['copias'], 1)

    def test_alugar_nao_funciona_por_get(self):
        resposta = self.cliente.get('/item/alugar/' + self.item['id'])
        self.assertEqual(resposta.status_code, 405)

    def test_importar_da_api_nao_duplica(self):
        dados = {'titulo': 'Alien', 'ano': '1979', 'poster': 'http://x/p.jpg'}
        self.cliente.post('/item/importar_api', data=dados)
        self.cliente.post('/item/importar_api', data=dados)
        self.assertEqual(len(models.carregar_itens()), 2)
        self.assertEqual(models.carregar_itens()[1]['poster_api'], 'http://x/p.jpg')

    def test_so_o_dono_exclui(self):
        outro = aplicacao.app.test_client()
        self.registrar(outro, 'Bia', 'bia@teste.com', 'abcd')
        outro.post('/item/excluir/' + self.item['id'])
        self.assertEqual(len(models.carregar_itens()), 1)
        self.cliente.post('/item/excluir/' + self.item['id'])
        self.assertEqual(len(models.carregar_itens()), 0)

    def test_excluir_conta_limpa_tudo(self):
        self.cliente.post('/naval/nova')
        self.cliente.post('/perfil/excluir')
        self.assertEqual(models.carregar_usuarios(), [])
        self.assertEqual(models.carregar_itens(), [])
        self.assertEqual(models.carregar_partidas(), [])


class TesteQuiz(TesteBase):
    def test_quiz_completo(self):
        self.registrar()
        self.cliente.post('/quiz/iniciar')
        for numero in range(1, 11):
            with self.cliente.session_transaction() as sessao:
                pergunta = jogos.buscar_pergunta(sessao['quiz']['ids'][numero - 1])
            if numero <= 6:
                opcao = pergunta['resposta']
            else:
                opcao = (pergunta['resposta'] + 1) % 4
            self.cliente.post('/quiz/responder', data={'numero': numero, 'opcao': opcao})
        self.cliente.get('/quiz/resultado')
        self.cliente.get('/quiz/resultado')  
        u = self.usuario()
        self.assertEqual(u['quiz_pontos'], 60)
        self.assertEqual(u['quiz_partidas'], 1)


class TesteNaval(TesteBase):
    def test_navios_sorteados(self):
        for i in range(50):
            celulas = []
            for navio in jogos.sortear_navios():
                celulas = celulas + navio
            self.assertEqual(len(celulas), 12)
            self.assertEqual(len(set(map(tuple, celulas))), 12)

    def test_partida_ate_a_vitoria(self):
        self.registrar()
        self.cliente.post('/naval/nova')
        partida = models.carregar_partidas()[0]
        for navio in partida['navios_pc']:
            for l, c in navio:
                self.cliente.post('/naval/' + partida['id'] + '/atirar', data={'l': l, 'c': c})
        self.assertEqual(models.carregar_partidas()[0]['status'], 'vitoria')
        self.assertEqual(self.usuario()['naval_vitorias'], 1)

    def test_nao_atira_duas_vezes_no_mesmo_lugar(self):
        self.registrar()
        self.cliente.post('/naval/nova')
        id_partida = models.carregar_partidas()[0]['id']
        self.cliente.post('/naval/' + id_partida + '/atirar', data={'l': 0, 'c': 0})
        self.cliente.post('/naval/' + id_partida + '/atirar', data={'l': 0, 'c': 0})
        self.assertEqual(models.carregar_partidas()[0]['tiros_jogador'].count([0, 0]), 1)

    def test_outra_pessoa_nao_acessa_a_partida(self):
        self.registrar()
        self.cliente.post('/naval/nova')
        id_partida = models.carregar_partidas()[0]['id']
        outro = aplicacao.app.test_client()
        self.registrar(outro, 'Bia', 'bia@teste.com', 'abcd')
        resposta = outro.get('/naval/' + id_partida)
        self.assertEqual(resposta.status_code, 302) 
        outro.post('/naval/' + id_partida + '/excluir')
        self.assertEqual(len(models.carregar_partidas()), 1)


if __name__ == '__main__':
    unittest.main()
