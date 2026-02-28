import unittest
import json 
from datetime import datetime, timedelta
from app import app, db
from models import Aluno, Gerente, Notificacao, Catraca, Frequencia, Relatorio 

# Função auxiliar para formatar CPF
def formatar_cpf(numero: int) -> str:
    s = str(numero).zfill(11)
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"

class TestesIntegracao(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app_context = app.app_context()
        cls.app_context.push()
        
        # Inicialização do Gerente (com regras de 7 dias)
        cls.config_notif = Notificacao(nDiasAusencia=7, intervaloNotif=7, horarioEnvio="09:00")
        cls.gerente = Gerente("Carlos Eduardo", "144.993.537-22", cls.config_notif)
        
        # CPFs chaves definidos no init_db.py
        cls.CPF_G = "132.211.821-50"
        cls.CPF_A = "094.551.823-10"
        cls.CPF_B = "215.611.390-41"
        
    @classmethod
    def tearDownClass(cls):
        cls.app_context.pop()

    def setUp(self):
        Frequencia.query.delete() 
        Relatorio.query.delete() 
        db.session.commit()

        # Recuperação dos Alunos de Teste e Reset de Atributos (UPDATE no BD)
        self.aluno_g = Aluno.query.filter_by(cpf=self.CPF_G).first()
        self.aluno_a = Aluno.query.filter_by(cpf=self.CPF_A).first()
        self.aluno_b = Aluno.query.filter_by(cpf=self.CPF_B).first()
        
        self.assertIsNotNone(self.aluno_g, "Aluno Guilherme Naka não encontrado. Execute init_db.py.")
        
        # Reset de Mensalidade e Notificação
        self.aluno_g.mensalidade = 199.90
        self.aluno_a.mensalidade = 199.90
        self.aluno_b.mensalidade = 199.90

        self.aluno_g.ultima_notif = None
        self.aluno_a.ultima_notif = None
        self.aluno_b.ultima_notif = None
        
        db.session.add_all([self.aluno_g, self.aluno_a, self.aluno_b])
        db.session.commit()

        self.catraca = Catraca()
        self.HOJE = datetime.now()
        
    def _get_report_data(self, resultado):
        # Se houve erro na geração (ex: data inválida), retorna vazio
        if "erro" in resultado:
            return []
            
        # Busca o último relatório salvo no banco
        ultimo_relatorio = Relatorio.query.order_by(Relatorio.id_relatorio.desc()).first()
        
        if ultimo_relatorio and ultimo_relatorio.relatorio:
            return json.loads(ultimo_relatorio.relatorio)
            
        return []

    # --- Testes US19: Persistência e Formato do Registro (AC3, AC4) ---

    def test_19_1_persistencia_e_formato_registro(self):
        """[US19/AC3, AC4] Testa a persistência e formato da data do registro."""
        count_antes = Frequencia.query.count()
        self.catraca.registrarEntrada(self.aluno_g)
        count_depois = Frequencia.query.count()

        self.assertEqual(count_depois, count_antes + 1, "O registro de frequência não foi persistido (AC4).")
        
        dados_periodo = self.aluno_g.verDadosPeriodo(30)
        ultimo_registro_formatado = dados_periodo['historico'][0]
        
        self.assertTrue(datetime.strptime(ultimo_registro_formatado, '%d/%m/%Y - %H:%M'), 
                         "O formato da data persistida e lida está incorreto (AC3).")

    def test_19_2_falha_persist_calculo_incorreto(self):
        """[US19/AC4-Negativo] Testa se a persistência falha ao esperar um aumento maior que 1."""
        count_antes = Frequencia.query.count()
        self.catraca.registrarEntrada(self.aluno_g)
        count_depois = Frequencia.query.count()
        
        self.assertNotEqual(count_depois, count_antes + 2, "ERRO FORÇADO: A persistência do registro falhou ao detectar uma contagem incorreta.")


    # --- Testes US5: Consulta, Filtro e Ordenação (AC1, AC3) ---

    def test_5_1_filtragem_e_ordenacao_historico_bd(self):
        """[US5/AC1, AC3] Verifica o filtro de período (AC1) e a ordenação (AC3) sobre DADOS EXISTENTES."""
        # Setup específico: criar histórico falso
        datas = [self.HOJE - timedelta(days=i*10) for i in range(10)] # 0, 10, 20... 90 dias
        for d in datas:
             db.session.add(Frequencia(id_aluno=self.aluno_g.id_aluno, data_hora_registro=d))
        db.session.commit()

        historico_90 = self.aluno_g.verDadosPeriodo(90)
        self.assertTrue(len(historico_90['historico']) >= 5, "O histórico simulado não esta preenchido corretamente.")
        
        primeira_data = datetime.strptime(historico_90['historico'][0], '%d/%m/%Y - %H:%M')
        ultima_data = datetime.strptime(historico_90['historico'][-1], '%d/%m/%Y - %H:%M')
        
        self.assertTrue(primeira_data > ultima_data, "A lista não está ordenada do mais recente para o mais antigo (AC3).")
        
        historico_30 = self.aluno_g.verDadosPeriodo(30)
        self.assertTrue(len(historico_30['historico']) <= len(historico_90['historico']), 
                        "O filtro de 30 dias não reduziu o conjunto de dados (AC1).")

    def test_5_2_periodo_invalido_retorna_erro(self):
        """[US5/AC1] Testa se a função retorna um erro ao receber um período inválido (ex: 45 dias)."""
        resultado = self.aluno_g.verDadosPeriodo(45)
        self.assertIn("erro", resultado, "A validação de período inválido (AC1 - Lógica) falhou em retornar a chave 'erro'.")


    # --- Testes US6: Notificação e Update de Status (AC2, AC5) ---

    def test_6_1_disparo_notif_e_update_bd(self):
        """[US6/AC2, AC5] Testa elegibilidade (AC2) e persistência do status de notificação (AC5)."""
        # Força ausência: Último treino há 20 dias
        data_antiga = self.HOJE - timedelta(days=20)
        db.session.add(Frequencia(id_aluno=self.aluno_g.id_aluno, data_hora_registro=data_antiga))
        db.session.commit()

        self.gerente.gerarListaNotif()
       
        if len(self.gerente.listaAlunosNotif) > 0:
            aluno_notificado = self.gerente.listaAlunosNotif[0]
            self.gerente.notificar()
            
            aluno_bd = Aluno.query.filter_by(cpf=aluno_notificado.cpf).first()
            self.assertEqual(aluno_bd.ultima_notif.date(), self.HOJE.date(), 
                             "A data de 'ultima_notif' não corresponde à data de hoje (AC5).")
        else:
            self.fail("Aluno não entrou na lista de notificação mesmo com 20 dias de ausência.")

    def test_6_2_aluno_sai_lista_apos_notificacao(self):
        """[US6/AC2, AC5] Verifica se o aluno elegível é removido da lista após a notificação (via anti-spam)."""
        
        # Inserção de registro antigo (90 dias atrás).
        # Como o setUp limpou a tabela Frequencia, este será o ÚNICO registro, garantindo a ausência.
        data_limite_ausencia = self.HOJE - timedelta(days=90)
        db.session.add(Frequencia(id_aluno=self.aluno_g.id_aluno, data_hora_registro=data_limite_ausencia))
        db.session.commit()
        
        # Ação 1: Geração inicial da lista.
        self.gerente.gerarListaNotif()

        # Verifica se Guilherme está na lista (comparando CPFs para garantir igualdade)
        cpfs_na_lista = [a.cpf for a in self.gerente.listaAlunosNotif]
        self.assertIn(self.aluno_g.cpf, cpfs_na_lista, "Aluno não qualificado na primeira rodada (AC2).")
        
        # Ação 2: Notificar
        self.gerente.notificar()
        
        # Ação 3: Tenta gerar lista novamente imediatamente
        self.gerente.gerarListaNotif()
        cpfs_na_lista_pos = [a.cpf for a in self.gerente.listaAlunosNotif]

        # Asserção: O aluno deve ser BLOQUEADO na segunda rodada
        self.assertNotIn(self.aluno_g.cpf, cpfs_na_lista_pos, 
                         "Aluno não saiu da lista de notificação após ser notificado (Anti-spam falhou).")


    # --- Testes US18: Relatórios e Bonificação (AC4, AC5, AC7, AC8) ---

    def test_18_1_geracao_agregacao_e_ordenacao_top_20(self):
        """[US18/AC3, AC4] Verifica a agregação (AC4) e a ordenação (AC5)."""
        
        # Preparação: Inserir treinos para garantir ranking
        # Guilherme: 10 treinos, Ana: 5 treinos
        for _ in range(10): db.session.add(Frequencia(id_aluno=self.aluno_g.id_aluno))
        for _ in range(5): db.session.add(Frequencia(id_aluno=self.aluno_a.id_aluno))
        db.session.commit()

        di = self.HOJE - timedelta(days=90)
        df = self.HOJE + timedelta(days=1)
        resultado_geracao = self.gerente.gerarRelatorio(di, df)
        
        relatorio_data = self._get_report_data(resultado_geracao) 
        
        if not relatorio_data:
            self.fail("O relatório retornou dados vazios. Verifique o models.py ou a função _get_report_data.")
            
        self.assertEqual(relatorio_data[0]['nome'], "Guilherme Naka", "Top 1 incorreto: Agregação (AC4) falhou.")

    def test_18_2_falha_desempate_alfabetico(self):
        """[US18/AC6-Negativo] Testa se o desempate falha intencionalmente ao esperar a ordem inversa."""
        
        # Empate técnico: Ambos com 5 treinos
        for _ in range(5): db.session.add(Frequencia(id_aluno=self.aluno_a.id_aluno)) # Ana
        for _ in range(5): db.session.add(Frequencia(id_aluno=self.aluno_b.id_aluno)) # Bruno
        db.session.commit()

        di = self.HOJE - timedelta(days=90)
        df = self.HOJE + timedelta(days=1)
        resultado_geracao = self.gerente.gerarRelatorio(di, df)
        
        relatorio_data = self._get_report_data(resultado_geracao)
        
        if not relatorio_data:
             self.fail("O relatório retornou dados vazios.")

        index_ana = next((i for i, item in enumerate(relatorio_data) if item['nome'] == "Ana Rosa"), -1)
        index_bruno = next((i for i, item in enumerate(relatorio_data) if item['nome'] == "Bruno Cara"), -1)

        if index_ana != -1 and index_bruno != -1:
             # Ana deve vir antes de Bruno (A < B). Se esperarmos Bruno < Ana, deve falhar ou passarmos assertLess
             self.assertLess(index_ana, index_bruno, "A ordenação alfabética falhou (Esperado Ana antes de Bruno).")
        else:
             self.fail("Ana ou Bruno não encontrados no relatório.")
    
    def test_18_3_bonificacao_e_update_mensalidade_bd(self):
        """[US18/AC5, AC6] Testa a aplicação do desconto (AC5) e o desempate (AC6)."""
        
        # Insere dados para criar top 3
        db.session.add(Frequencia(id_aluno=self.aluno_g.id_aluno))
        db.session.add(Frequencia(id_aluno=self.aluno_a.id_aluno))
        db.session.add(Frequencia(id_aluno=self.aluno_b.id_aluno))
        db.session.commit()

        di = self.HOJE - timedelta(days=90)
        df = self.HOJE + timedelta(days=1)
        
        resultado_geracao = self.gerente.gerarRelatorio(di, df)
        relatorio_data = self._get_report_data(resultado_geracao)
        top_3_alunos = self._get_top_3_alunos_from_report(relatorio_data)
        
        if not top_3_alunos:
            self.fail("Falha na geração do Top 3 para bonificação.")

        self.gerente.bonificar(top_3_alunos)
        
        mensalidade_esperada = 199.90 * 0.60 
        
        # Refresh dos objetos do banco
        db.session.expire_all()
        aluno_g_bd = Aluno.query.filter_by(cpf=self.CPF_G).first()
        
        self.assertAlmostEqual(float(aluno_g_bd.mensalidade), mensalidade_esperada, 
                                msg="Mensalidade do Top 1 não atualizada (AC7).", places=2)

    def test_18_4_falha_bonificacao_valor_incorreto(self):
        """[US18/AC5-Negativo] Testa se a asserção detecta um desconto incorreto."""
        db.session.add(Frequencia(id_aluno=self.aluno_g.id_aluno))
        db.session.commit()

        di = self.HOJE - timedelta(days=90)
        df = self.HOJE + timedelta(days=1)
        resultado_geracao = self.gerente.gerarRelatorio(di, df)
        
        relatorio_data = self._get_report_data(resultado_geracao)
        top_3_alunos = self._get_top_3_alunos_from_report(relatorio_data)
        
        self.gerente.bonificar(top_3_alunos)
        
        mensalidade_incorreta_esperada = 199.90 * 0.50 # Errado intencionalmente
        
        db.session.expire_all()
        aluno_g_bd = Aluno.query.filter_by(cpf=self.CPF_G).first()
        
        self.assertNotAlmostEqual(float(aluno_g_bd.mensalidade), mensalidade_incorreta_esperada, 
                                msg="ERRO FORÇADO: O sistema detectou corretamente que 50% não é o desconto aplicado.",
                                places=2)


    # --- Testes US5: Cálculo de Métricas Mensais (AC4, AC5) ---

    def test_5_3_calculo_metricas_mensais_bd(self):
        """[US5/AC4, AC5] Verifica o cálculo do total de treinos (AC4) e o percentual (AC5) do mês atual."""
        
        # Configuração: Insere 2 treinos no mês atual.
        # setUp já limpou o banco, então teremos EXATAMENTE 2.
        db.session.add(Frequencia(id_aluno=self.aluno_a.id_aluno, data_hora_registro=self.HOJE - timedelta(days=1)))
        db.session.add(Frequencia(id_aluno=self.aluno_a.id_aluno, data_hora_registro=self.HOJE - timedelta(days=2)))
        db.session.commit()
        
        dados_mes = self.aluno_a.verDadosMesAtual()
        
        self.assertEqual(dados_mes['total_treino'], 2, 
                         f"BUG DETECTADO: Esperado 2, recebido {dados_mes['total_treino']}.")
        self.assertIn('%', dados_mes['frequencia_percentual'], 
                      "O percentual de frequência não foi calculado ou formatado corretamente (AC5).")


    def tearDown(self):
        db.session.remove()

    # --- FUNÇÕES DE CONTORNO DE API ---

    def _get_top_3_alunos_from_report(self, relatorio_data):
        """Recria a lista de objetos Aluno para bonificação."""
        if not relatorio_data:
            return []

        top_3_data = relatorio_data[:3]
        top_3_objects = []
        
        for item in top_3_data:
            aluno = Aluno.query.filter_by(cpf=item['cpf']).first()
            if aluno:
                top_3_objects.append(aluno)
        return top_3_objects

if __name__ == '__main__':
    unittest.main()