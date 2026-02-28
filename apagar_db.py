from app import app
from database import db
from models import Aluno, Frequencia, Relatorio

with app.app_context():
    print("Iniciando limpeza...")

    try:
        # 1. Apagar registros da tabela filha (Frequencia)
        num_freq = db.session.query(Frequencia).delete()
        print(f"{num_freq} registros de frequência apagados.")

        # 2. Apagar registros da tabela pai (Aluno)
        num_alunos = db.session.query(Aluno).delete()
        print(f"{num_alunos} alunos apagados.")

        num_relatorios = db.session.query(Relatorio).delete()
        print(f"{num_relatorios} relatorios apagados.")

        # 3. Confirmar alterações
        db.session.commit()
        print("Limpeza concluída com sucesso!")

    except Exception as e:
        db.session.rollback() # Desfaz se der erro
        print(f"Erro ao limpar banco: {e}")