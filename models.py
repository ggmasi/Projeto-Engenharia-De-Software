from datetime import datetime, timedelta, time
import json
from typing import List, Optional
from interfaces import Observer, Subject
from database import db
from abc import ABCMeta

SQLAlchemyMeta = type(db.Model)

class CombinedMeta(SQLAlchemyMeta, ABCMeta):
    pass


class Frequencia(db.Model):

    __tablename__ = 'Frequencia' # nome da tabela

    id_frequencia = db.Column(db.Integer, primary_key = True) # define a coluna da chave primaria com id_frequencia, id unico para cada registro de frequencia
    data_hora_registro = db.Column(db.DateTime, default=datetime.now) # define a coluna data hora registro, se nao for preenchido (default) preencher com agora
    id_aluno = db.Column(db.Integer, db.ForeignKey('Aluno.id_aluno'), nullable=False) # nullable exige que toda frequencia esteja associada a um aluno
    # definicao da chave estrangeira ForeignKey aluno

    def registrarFreq(self):
        self.data_hora_registro = datetime.now()
        db.session.add(self) # adiciona self ao bd
        db.session.commit() # confirmacao transacao

    @classmethod 
    def ultimoDiaAtivo(cls, id_aluno):
        ultimo = (cls.query.filter_by(id_aluno=id_aluno) 
            .order_by(cls.data_hora_registro.desc()).first()) # ordena decrescente (mais recente pro mais antigo) e first seleciona o primeiro
        return ultimo.data_hora_registro if ultimo else None # retorna ultimo se existir, senao nao retorna nada
    # O decorador '@classmethod' indica que este método pertence à classe (cls), 
    # e não a uma instância específica. É usado para fazer consultas no banco de dados.
    # query = consulta, filter = filtra aqueles que pertencem a id_aluno
    @classmethod
    def getDiasAtivos(cls, id_aluno, periodo_dias):
        data_limite = datetime.now() - timedelta(days=periodo_dias) # pega a data limite, ou seja, os registro ate essa data
        registros = (cls.query.filter_by(id_aluno=id_aluno) 
            .filter(cls.data_hora_registro >= data_limite)
            .order_by(cls.data_hora_registro.desc()).all()) # ordena todos de ordem decrescente
        # filtra para o id aluno escolhido
            # filtra os registros que respeitam a data limite
        return [r.data_hora_registro for r in registros] # retorna todos os registros
    # esse eh um metodo da classe cls que no caso eh utilizada para realizar consultas
    @classmethod
    def dadosFreqMesAtual(cls, id_aluno):
        agora = datetime.now()
        registros = cls.query.filter_by(id_aluno=id_aluno)\
            .filter(db.extract('month', cls.data_hora_registro) == agora.month)\
            .filter(db.extract('year', cls.data_hora_registro) == agora.year)\
            .all() # extrai os registros que o mes e o ano correspondem 
        return [r.data_hora_registro for r in registros] # retorna todos os registros

class FrequenciaView:
    
    def mostrarUltimoDia(self, d: datetime): # funcao que retorna o ultimo dia de registro de treino
        return f"Último treino: {d.strftime('%d/%m/%Y %H:%M') if d else 'Nenhum'}" # retorna data se d, senao 'Nenhum'
        
    def mostrarDadosMes(self, d: list): # funcao que retorna os dados do mes
        dias_unicos = {data.date() for data in d}
        # d: lista de registros de treino
        qtd = len(d)
        qtd_dias_unicos = len(dias_unicos) #qtd recebe o tamanho (len) de d que corresponde a quantidade de registros de treino
        agora = datetime.now() # agora recebe a data e a hora atual
        n_dias_do_mes = agora.day # calendar.monthrange(ano, mês) retorna (dia_da_semana_do_primeiro_dia, total_de_dias_no_mês) e [1] corresponde no caso ao total_de_dias_no_mês
 
        porcentagem = (qtd_dias_unicos/n_dias_do_mes)*100

        return {
            "total_treino": qtd,
            "frequencia_percentual": f"{porcentagem:.1f}%",
            "mensagem": f"Você treinou {qtd} vez(es) este mês em {qtd_dias_unicos} dia(s) ({porcentagem:.1f}% de presença)."
        }

    def mostrarDadosPeriodo(self, d: list): # funcao que retorna os dados de um determinado periodo
        dias_ordenados = sorted(d, reverse=True) # Ordena a lista de datas em ordem decrescente (do mais recente para o mais antigo)
        lista_formatada = [d.strftime('%d/%m/%Y - %H:%M') for d in dias_ordenados] # formatacao
        
        return{
            "historico" : lista_formatada
        }

    



class FrequenciaController:

    def __init__(self, aluno_model): # construtor
        self.view = FrequenciaView() # instancia de View (estao conectadas no diagrama de classes)
        self.aluno_id = aluno_model.id_aluno
        self.model = Frequencia(id_aluno=self.aluno_id) # instancia de Model (estao conectados no diagrama de classe)

    def registrarFreq(self): # registra a frequencia
        self.model.registrarFreq() # chama a funcao do model
        self.model = Frequencia(id_aluno=self.aluno_id)

    def ultimoDia(self): # retorna o ultimo dia ativo chamando view
        data = Frequencia.ultimoDiaAtivo(self.aluno_id)
        return self.view.mostrarUltimoDia(data)
    
    def getUltimoDiaData(self): # retorna a data do ultimo dia ativo 
        return Frequencia.ultimoDiaAtivo(self.aluno_id)
    
    def freqMesAtual(self): # retorna a frequencia do mes atual chamando view
        dados = Frequencia.dadosFreqMesAtual(self.aluno_id)
        return self.view.mostrarDadosMes(dados)

    def freqPeriodo(self, p: int): # retorna a frequencia no periodo
        if p not in [30, 60, 90]: # se periodo nao for 30 60 90 retorna "erro": "Período inválido."
            return {"erro": "Período inválido."}
        dados = Frequencia.getDiasAtivos(self.aluno_id, p)
        return self.view.mostrarDadosPeriodo(dados) 

class Aluno(db.Model, Observer, metaclass=CombinedMeta):

    __tablename__ = 'Aluno' # tabela aluno

    id_aluno = db.Column(db.Integer, primary_key = True) # chave primaria
    nome = db.Column(db.String(255), nullable = False) # campo nao pode ser nulo de ate 255 letras 
    cpf = db.Column(db.String(14), unique=True, nullable=False) # 14 espaços, tem que ser unico e nao pode ser nulo
    email = db.Column(db.String(255))
    mensalidade = db.Column(db.Numeric(10, 2), default=0.0) # 10 casas decimais e 2 apos a virgula, default = 0.0
    ultima_notif = db.Column(db.DateTime, nullable=True)

    def __init__(self, nome, cpf, email, mensalidade=100.0, ultima_notif=None): # construtor aluno
        self.nome = nome
        self.cpf = cpf
        self.email = email
        self.mensalidade = mensalidade
        self.ultima_notif = ultima_notif

    #atribuição do objeto FrequenciaController como atributo de Aluno
    @property
    def frequencia(self):
        if not hasattr(self, '_frequencia_ctrl'):
            self._frequencia_ctrl = FrequenciaController(self)
        return self._frequencia_ctrl

    def update(self, data: datetime): # reseta ultima notif
        self.ultima_notif = data.replace(hour=0, minute=0, second=0, microsecond=0)

    def getNome(self):
        return self.nome

    def getMensalidade(self):
        return self.mensalidade

    def getUltimaNotif(self):
        if (self.ultima_notif == None):
            return "Sem registros."
        else:
            return self.ultima_notif

    def getEmail(self):
        return self.email

    def setMensalidade(self, val):
        self.mensalidade = val

    def verDadosMesAtual(self):
        return self.frequencia.freqMesAtual()
        
    def verDadosPeriodo(self, p: int):
        return self.frequencia.freqPeriodo(p)

class Gerente(Subject):
    def __init__(self, nome, cpf, notificacao): # construtor para gerente
        self.nome = nome
        self.cpf = cpf
        self.notificacao = notificacao
        self.listaNotificacao = []
        self.listaAlunosNotif = []
        
    @property
    def alunos(self):
        return Aluno.query.all()
    
    @property
    def relatorios(self):
        return Relatorio.query.order_by(Relatorio.data_inicial.asc(), Relatorio.data_final.asc()).all()
    
    def add_aluno(self, aluno):
        db.session.add(aluno)
        db.session.commit()
        
    def remove_aluno(self, aluno):
        db.session.delete(aluno)
        db.session.commit()
        
    def gerarListaNotif(self):
        self.listaAlunosNotif = []
        self.listaNotificacao = []
        
        hoje = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        nDiasAusencia = self.notificacao.getNDiasAusencia() # NDiasAusencia eh o numero de dias de ausencia que o gerente determinou para gerar a notificacao
        intervaloNotif = self.notificacao.getIntervaloNotif()
        
        for aluno in self.alunos:
            ultimo_treino = aluno.frequencia.getUltimoDiaData()
            dias_ausencia = 0

            if ultimo_treino is None: # nunca treinou 
                dias_ausencia = 9999
            else:
                dias_ausencia = (hoje - ultimo_treino).days # dias ausencia eh hoje - ultimo treino
            
            if dias_ausencia >= nDiasAusencia: # se numero de diasausencia for maior que NDiasAusencia
                
                pode_notificar = True # pode notificar
                
                ultima_notif = aluno.getUltimaNotif() # antes de notificar, tem que verificar se a ultima notif ate hoje respeita o intervaloNotif (determinado tambem pelo gerente)
                if ultima_notif:
                    if isinstance(ultima_notif, str):
                        diferenca_dias_notif = intervaloNotif + 1
                    else: 
                        diferenca_dias_notif = (hoje - ultima_notif).days
                    if diferenca_dias_notif < intervaloNotif:
                        pode_notificar = False # se a diferenca for menor, nao podemos mais notificar
                        
                if pode_notificar:
                    self.listaAlunosNotif.append(aluno) # adiciona o aluno na lista
                    
                    data_ultima_str = ultimo_treino.strftime('%d/%m/%Y') if ultimo_treino else "Nunca" # data do ultimo treino, se nao existe, eh nunca
                    msg = f"{aluno.getNome()} - Última visita: {data_ultima_str} ({dias_ausencia} dias de ausência)"
                    self.listaNotificacao.append(msg) # adiciona na lista de notificacao a mensagem
                    
        self.listaNotificacao.sort(key=lambda x: x.split(' - ')[0])
        # Exemplo: Se 'x' é "15/06/2025 - Nova mensagem", ele se torna ["15/06/2025", "Nova mensagem"].
        # '[0]' seleciona o primeiro elemento dessa nova lista, que é a data (ex: "15/06/2025").
        # A ordenação será baseada nesta string de data

        return {"mensagem": f"Lista de notificação gerada. {len(self.listaAlunosNotif)} alunos qualificados para notificação.",
                "total_notificacoes": len(self.listaAlunosNotif)} # len(self.listaAlunosNotif) eh o tamanho da lista

    def notificar(self):
        #verifica se a lista de alunos para notificar está vazia.
        #se estiver vazia, retorna imediatamente
        if not self.listaAlunosNotif:
            return {"mensagem": "Nenhum aluno na lista de notificação para processar."}

        #captura o momento exato do envio (timestamp) para atualizar o registro do aluno
        hoje = datetime.now()
        alunos_notificados = []#lista auxiliar para guardar o log do que foi feito
        
        #percorre cada aluno que foi identificado como ausente
        for aluno in self.listaAlunosNotif:
            mensagem_enviada = self.notificacao.notificarAluno(aluno) #delega para o objeto 'notificacao' a tarefa de criar o texto da mensagem
            
            aluno.update(hoje) # reseta ultima notif
            db.session.add(aluno)

            alunos_notificados.append({"nome": aluno.getNome(), "mensagem": mensagem_enviada})

        db.session.commit() #salva as atlerações feitas no BD
        
        #retorna um dicionário com o resumo da operação e os detalhes de quem recebeu mensagem
        return {"mensagem": f"Notificação enviada com sucesso para {len(alunos_notificados)} alunos.",
                "detalhes": alunos_notificados}

    def bonificar(self, alunos):
        for aluno in alunos:
            desconto = 0.6 # a nova mensalidade eh -40%, ou seja, eh a mensalidade atual*60%
            nova_mensalidade = float(aluno.getMensalidade())*desconto
            aluno.setMensalidade(nova_mensalidade)

            db.session.add(aluno)
        db.session.commit()

    def gerarRelatorio(self, DI: datetime, DF: datetime): # metodo para gerar um relatorio de frequencia para um periodo especifico
    # DI data time inicial DF data time final t trimestre a ano

        if(DF < DI):
            return {"erro": "Insira uma data válida."}

        relatorio_existente = Relatorio.query.filter_by(data_inicial=DI, data_final=DF).first()

        if relatorio_existente:
            data_i = DI.strftime('%d/%m/%Y')
            data_f = DF.strftime('%d/%m/%Y')
            return {"erro": f"Já existe um relatório gerado para o período de {data_i} a {data_f}."}

        frequencias_alunos = []
        
        for aluno in self.alunos:
            historico = Frequencia.query.filter_by(id_aluno=aluno.id_aluno).all()
            
            dias_treino = [d for d in historico if DI <= d.data_hora_registro <= DF]
            
            frequencias_alunos.append({
                "aluno": aluno,
                "frequencia_count": len(dias_treino)
            })

        frequencias_alunos.sort(key=lambda x:(-x['frequencia_count'], x['aluno'].getNome()))
        # ordena os alunos por 1º criterio - frequencia, caso empate, nome
        top_20_data = frequencias_alunos[:20]
        
        dados_relatorio = [
            {
                "nome": item['aluno'].getNome(),
                "cpf": item['aluno'].cpf,
                "email": item['aluno'].email,
                "frequencia": item['frequencia_count']
            }
            for item in top_20_data
        ]
        
        novo_relatorio = Relatorio(DI, DF, dados_relatorio)
        db.session.add(novo_relatorio)

        todos_relatorios = Relatorio.query.order_by(Relatorio.data_final.asc()).all()
        
        if len(self.relatorios) > 4:
            relatorio_removido = todos_relatorios[0]
            db.session.delete(relatorio_removido)
            # remove o relatorio mais antigo se a lista chegar a 5 relatorios
        db.session.commit()

        return {
            "mensagem": f"Relatório gerado com sucesso"
        }

    def verListaNotificacao(self):
        if not self.listaNotificacao:
            return ["Nenhuma notificação pendente"]
        
        return self.listaNotificacao


class Relatorio(db.Model):

    __tablename__ = 'Relatorio'

    id_relatorio = db.Column(db.Integer, primary_key=True)
    data_inicial = db.Column(db.DateTime, nullable=False)
    data_final = db.Column(db.DateTime, nullable=False)
    relatorio = db.Column(db.Text, nullable=False)

    def __init__(self, dataInicial: datetime, dataFinal: datetime, relatorioDados):
        self.data_inicial = dataInicial
        self.data_final = dataFinal
        #converte a lista de dicionários para String JSON
        self.relatorio = json.dumps(relatorioDados, default=str)

    def getDataInicial(self):
        return self.data_inicial

    def getDataFinal(self):
        return self.data_final

    def viewRelatorio(self):
        header = f"--- Relatório: {self.data_inicial}-{self.data_final} ---" #cria um cabeçalho simples exibindo as datas cruas (objetos datetime)
        periodo = f"Período: {self.data_inicial.strftime('%d/%m/%Y')} a {self.data_final.strftime('%d/%m/%Y')}"#formata as datas de início e fim para o padrão brasileiro (dia/mês/ano) usando strftime

        lista_top = ["Posição | Nome | Frequência (dias)"] #inicia a lista que servirá de visualização com os títulos das colunas
        lista_top.append("--------------------------------") #adiciona uma linha separadora estética

        dados = []
        #verifica se o campo 'relatorio' não está vazio
        if(self.relatorio):
            dados = json.loads(self.relatorio) #converte a String JSON salva no banco de volta para uma Lista de Dicionários Python

        #loop 'enumerate' para pegar tanto o índice (i) quanto o dado do aluno (aluno_data)
        for i, aluno_data in enumerate(dados):
            #adiciona a linha formatada na lista:
            #{i+1:7}  -> Imprime a posição (i+1) ocupando fixamente 7 espaços (para alinhar a tabela)
            #{aluno_data['nome']} -> Imprime o nome do aluno
            #{aluno_data['frequencia']:17} -> Imprime a frequência ocupando fixamente 17 espaços
            lista_top.append(f"{i+1:7} | {aluno_data['nome']} | {aluno_data['frequencia']:17}")

        return [header, periodo] + lista_top #retorna uma lista única concatenando o cabeçalho, o período e as linhas da tabela gerada

class Notificacao:
    
    def __init__(self, nDiasAusencia=7, intervaloNotif=7, horarioEnvio=time(9, 0)):
        self.nDiasAusencia = nDiasAusencia
        self.intervaloNotif = intervaloNotif
        
        if isinstance(horarioEnvio, str): # verifica se horarioEnvio esta no formato de uma str (ex: "09:30")
            try:
                h, m = map(int, horarioEnvio.split(':')) # separa a string pelo :, converte para int e coloca em h e m
                self.horarioEnvio = time(h, m) # cria um objeto time
            except:
                self.horarioEnvio = time(9, 0) # em caso de falha, define horario como 9:00
        else:
            self.horarioEnvio = horarioEnvio # se entrar nessa condicao, quer dizer que horarioEnvio ja esta no formato adequado

    def getNDiasAusencia(self):
        return self.nDiasAusencia
        
    def getIntervaloNotif(self):
        return self.intervaloNotif
        
    def getHorarioEnvio(self):
        return self.horarioEnvio
        
    def setNDiasAusencia(self, n: int):
        self.nDiasAusencia = n
        
    def setIntervaloNotif(self, i: int):
        self.intervaloNotif = i
        
    def setHrEnvio(self, t: str):
        try:
            h, m = map(int, t.split(':'))
            self.horarioEnvio = time(h, m)
        except ValueError:
            pass # em caso de erro, mantem o valor antigo
        
    def notificarAluno(self, a):
        return self.gerarMensagem(a)
        
    def gerarMensagem(self, a):
        ultimo_treino = a.frequencia.getUltimoDiaData()

        if(ultimo_treino):
            data_str = ultimo_treino.strftime("%d/%m/%Y")
            msg = f"Olá {a.nome}, notamos sua ausência! Sua última visita foi em {data_str}. Volte a treinar!"
        else:
            msg = f"Olá {a.nome}, sentimos sua falta! Você ainda não realizou seu primeiro treino."

        return msg

class Catraca:

    def registrarEntrada(self, a):
        a.frequencia.registrarFreq()
