from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import datetime
from database import db
import json

# Inicializa a aplicação Flask
app = Flask(__name__)



# Cria um filtro para ser usado no HTML para ler os dados do relatório que estão salvos como texto no banco.
@app.template_filter('from_json')
def from_json_filter(s):
    if s:
        return json.loads(s)
    return []

# Configurações de conexão para o banco MySQL remoto (FreeSQLDatabase)
db_config = {
    "host": "",
    "user": "",
    "password": "",
    "database": ""
}

# Conexão para o SQLAlchemy
app.config['SQLALCHEMY_DATABASE_URI'] = ''
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializa o objeto do banco de dados com a configuração do app
db.init_app(app)

# Importa os modelos (Tabelas) DEPOIS de iniciar o banco para evitar erros de dependência circular
from models import Aluno, Gerente, Notificacao, Catraca, Relatorio

# Cria configuração padrão de notificação
config_notif = Notificacao(nDiasAusencia=7, intervaloNotif=7, horarioEnvio="09:00")

# Instancia o Gerente (controlador principal das ações administrativas)
gerente = Gerente("Carlos Silva", "931.352.930-09", config_notif)



# Instancia a Catraca (controlador de acesso)
catraca = Catraca()

# Exibe a lista de todos os alunos cadastrados, ordenados alfabeticamente.
@app.route("/")
def home():
    alunos_db = Aluno.query.order_by(Aluno.nome).all()
    return render_template("index.html", alunos=alunos_db)


# Rota chamada quando clica em "Passar Catraca".
# Verifica se o CPF existe e registra a frequência.
@app.route("/catraca/<cpf>", methods=["POST"])
def passarCatraca(cpf):
    aluno = Aluno.query.filter_by(cpf=cpf).first()

    if not aluno:
        return jsonify({"erro": "Aluno não encontrado"}), 404
    
    catraca.registrarEntrada(aluno)

    return jsonify({
        "mensagem": f"Acesso liberado! Bom treino, {aluno.getNome()}.",
        "horario": datetime.now().strftime("%d/%m/%Y %H:%M")
    }), 200


# Mostra o perfil do aluno, estatísticas do mês atual e o último treino.
@app.route("/aluno/<cpf>/frequencia")
def alunoFrequencia(cpf):
    aluno = Aluno.query.filter_by(cpf=cpf).first()
    if not aluno:
        return jsonify({"erro": "Aluno não encontrado"}), 404
    
    dados_mes = aluno.verDadosMesAtual()
    ultimo_treino = aluno.frequencia.ultimoDia()

    return render_template("aluno_frequencia.html", 
                           aluno=aluno,
                           dados_mes=dados_mes,
                           ultimo_treino=ultimo_treino)

# Retorna JSON com os dias de treino para preencher a lista via js (aceita parâmetros dinâmicos: 30, 60 ou 90 dias.)
@app.route("/aluno/<cpf>/historico/<int:dias>")
def aluno_historico(cpf, dias):
    aluno = Aluno.query.filter_by(cpf=cpf).first()
    if not aluno:
        return jsonify({"erro": "Aluno não encontrado"}), 404
    
    return jsonify(aluno.verDadosPeriodo(dias))

# Gera a lista de alunos ausentes baseada nas regras atuais e exibe na tela.
@app.route("/gerente/notificacoes")
def painel_notificacoes():
    status = gerente.gerarListaNotif()
    lista = gerente.verListaNotificacao()
    return render_template("gerente_notificacoes.html",
                           stats=status,
                           lista=lista,
                           config=gerente.notificacao)

# Disparado pelo botão "Enviar Notificações Agora".
# Efetiva o envio e atualiza a data da 'ultima_notif' no banco de dados.
@app.route("/gerente/enviar_notificacoes", methods=["POST"])
def enviar_notificacoes():
    resultado = gerente.notificar()
    return jsonify(resultado)

# Recebe os novos parâmetros (dias de ausência, intervalo) e atualiza o objeto Notificacao.
@app.route("/gerente/configurar_notificacao", methods=["POST"])
def configurar_notif():
    dias = int(request.form.get("dias"))
    intervalo = int(request.form.get("intervalo"))
    hora = request.form.get("hora")

    gerente.notificacao.setNDiasAusencia(dias)
    gerente.notificacao.setIntervaloNotif(intervalo)
    gerente.notificacao.setHrEnvio(hora)

    return redirect(url_for("painel_notificacoes"))

# Exibe a lista de relatórios já gerados e salvos no banco.
@app.route("/gerente/relatorios")
def relatorios():
    return render_template("gerente_relatorios.html", relatorios=gerente.relatorios)

# Cria um novo relatório no banco com base nas datas de início e fim recebidas.
@app.route("/gerente/gerar_relatorio", methods=["POST"])
def gerar_relatorio():
    di_str = request.form.get("data_inicial")
    df_str = request.form.get("data_final")

    try:
        di = datetime.strptime(di_str, "%Y-%m-%d")
        df = datetime.strptime(df_str, "%Y-%m-%d")

        resultado = gerente.gerarRelatorio(di, df)
        

        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 400
    

# Ação exclusiva do botão "Bonificar Top 3". 
# Lê o JSON do relatório, encontra os 3 melhores alunos e aplica desconto na mensalidade.
@app.route("/gerente/bonificar_relatorio/<int:id_relatorio>", methods=["POST"])
def bonificar_relatorio(id_relatorio):
    rel = Relatorio.query.get(id_relatorio)
    
    if not rel:
        return jsonify({"erro": "Relatório não encontrado."}), 404
    
    

    try:
        dados = json.loads(rel.relatorio)
        
        top_3_dados = dados[:3]
        
        alunos_objs = []
        nomes_bonificados = []

        for d in top_3_dados:
            aluno = Aluno.query.filter_by(cpf=d['cpf']).first()
            if aluno:
                alunos_objs.append(aluno)
                nomes_bonificados.append(aluno.getNome())
        
        if alunos_objs:
            gerente.bonificar(alunos_objs)
            
            msg = f"Bonificação aplicada com sucesso para: {', '.join(nomes_bonificados)}."
            return jsonify({"mensagem": msg})
        else:
            return jsonify({"erro": "Nenhum aluno elegível encontrado neste relatório."}), 400

    except Exception as e:
        return jsonify({"erro": f"Erro ao processar bonificação: {str(e)}"}), 500
    

# Inicia o servidor Flask em modo Debug (reinicia ao salvar arquivos)
if __name__ == "__main__":
    app.run(debug=True)
