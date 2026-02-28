from app import app
from database import db
from models import Aluno

def populando_db():
    with app.app_context():
        print("Criando tabelas no BD...")
        db.drop_all()
        # Criação das tabelas 
        db.create_all()

        # Verifica se a tabela Aluno está vazia.
        if Aluno.query.count() == 0:
            print("Tabela Aluno vazia. Inserindo 25 alunos base...")

            alunos_para_inserir = [
                # 01. Aluno específico para os testes 
                Aluno(nome="Guilherme Naka", cpf="132.211.821-50", 
                      email="guilherme.teste@hotmail.com", mensalidade=200.00, ultima_notif=None),
                
                # 02. Aluno específico para os testes 
                Aluno(nome="Ana Rosa", cpf="094.551.823-10", 
                      email="ana.teste@hotmail.com", mensalidade=200.00, ultima_notif=None),
                
                # 03. Aluno específico para os testes 
                Aluno(nome="Bruno Cara", cpf="215.611.390-41", 
                      email="bruno.teste@hotmail.com", mensalidade=200.00, ultima_notif=None),
                
                # 04. 
                Aluno(nome="Mariana Pereira", cpf="902.197.280-89", 
                      email="marianapereira@gmail.com", mensalidade=200.00, ultima_notif=None),

                # 05. 
                Aluno(nome="Pedro Henrique", cpf="723.313.680-74", 
                      email="pedroh@hotmail.com", mensalidade=200.00, ultima_notif=None),

                # 06. 
                Aluno(nome="Juliana Santos", cpf="678.095.150-12", 
                      email="julianasantos@outlook.com", mensalidade=200.00, ultima_notif=None),

                # 07. 
                Aluno(nome="Rafael Lima", cpf="872.419.650-94", 
                      email="rafaellima@yahoo.com.br", mensalidade=200.00, ultima_notif=None),

                # 08. 
                Aluno(nome="Camila Reis", cpf="759.407.220-08", 
                      email="camilareis.personal@gmail.com", mensalidade=200.00, ultima_notif=None),

                # 09. 
                Aluno(nome="Felipe Silva", cpf="756.109.040-48", 
                      email="felipesilva@bol.com.br", mensalidade=200.00, ultima_notif=None),
                      
                # 10. 
                Aluno(nome="Sofia Mendes", cpf="213.739.130-96", 
                      email="sofiam@outlook.com", mensalidade=200.00, ultima_notif=None),

                # 11. 
                Aluno(nome="Mateus Rocha", cpf="644.731.070-00", 
                      email="mateusrocha@hotmail.com", mensalidade=200.00, ultima_notif=None),

                # 12. 
                Aluno(nome="Larissa Souza", cpf="947.463.020-81", 
                      email="larissasouza.fit@gmail.com", mensalidade=200.00, ultima_notif=None),

                # 13. 
                Aluno(nome="Gustavo Alves", cpf="121.730.390-16", 
                      email="gustavoalves@yahoo.com.br", mensalidade=200.00, ultima_notif=None),

                # 14. 
                Aluno(nome="Aline Ferreira", cpf="647.538.910-20", 
                      email="alineferreira@gmail.com", mensalidade=200.00, ultima_notif=None),
                      
                # 15. 
                Aluno(nome="Lucas Oliveira", cpf="117.770.280-00", 
                      email="lucasoliveira@outlook.com", mensalidade=200.00, ultima_notif=None),

                # 16. 
                Aluno(nome="Beatriz Costa", cpf="910.647.280-00", 
                      email="beatrizc@hotmail.com", mensalidade=200.00, ultima_notif=None),

                # 17. 
                Aluno(nome="Daniel Martins", cpf="743.607.820-80", 
                      email="danielm@gmail.com", mensalidade=200.00, ultima_notif=None),

                # 18. 
                Aluno(nome="Evelyn Ribeiro", cpf="206.532.210-10", 
                      email="evelynribeiro@yahoo.com.br", mensalidade=200.00, ultima_notif=None),

                # 19. 
                Aluno(nome="João Paulo", cpf="237.698.370-37", 
                      email="joaopaulojr@gmail.com", mensalidade=200.00, ultima_notif=None),
                      
                # 20. 
                Aluno(nome="Vitória Nunes", cpf="140.108.650-08", 
                      email="vitorianunes@outlook.com", mensalidade=200.00, ultima_notif=None),

                # 21. 
                Aluno(nome="Ricardo Gomes", cpf="191.774.140-55", 
                      email="ricardogomes@hotmail.com", mensalidade=200.00, ultima_notif=None),

                # 22. 
                Aluno(nome="Gabriela Dantas", cpf="812.343.022-24", 
                      email="gabrielad@gmail.com", mensalidade=200.00, ultima_notif=None),

                # 23. 
                Aluno(nome="Thiago Barbosa", cpf="402.123.400-23", 
                      email="thiagobarbosa@yahoo.com.br", mensalidade=200.00, ultima_notif=None),

                # 24. 
                Aluno(nome="Isabela Cruz", cpf="867.213.000-24", 
                      email="isabelacruz@gmail.com", mensalidade=200.00, ultima_notif=None),
                      
                # 25.
                Aluno(nome="Henrique Dias", cpf="456.833.300-25", 
                      email="henriquedias@hotmail.com", mensalidade=200.00, ultima_notif=None),
            ]

            db.session.add_all(alunos_para_inserir)
            db.session.commit()
            print(f"Total de {len(alunos_para_inserir)} alunos inseridos com sucesso!")
        else:
            print(f"Tabela Aluno já contém {Aluno.query.count()} registros. Nenhuma inserção base realizada.")

if __name__ == '__main__':
    populando_db()