# update_db.py (ou update_data.py)
# Script de simulação de histórico e atualização de mensalidades.

from app import app
from database import db
from models import Aluno, Frequencia
from datetime import datetime, timedelta
import random

def simular_historico_e_atualizar_mensalidades():
    with app.app_context():
        print("--- INICIANDO ATUALIZAÇÃO E SIMULAÇÃO DE HISTÓRICO ---")

        # 1. Limpar Frequências Atuais para garantir um novo histórico limpo e consistente
        # OPERAÇÃO BD: DELETE FROM Frequencia
        Frequencia.query.delete()
        db.session.commit()
        print("Limpeza da tabela Frequencia concluída.")

        # 2. Iterar sobre todos os alunos para criar o histórico e atualizar a mensalidade
        alunos = Aluno.query.all()
        data_hoje = datetime.now()
        
        # Período de histórico longo (entre 90 e 180 dias atrás)
        dias_atras_historico = random.randint(90, 180)
        data_inicio_historico = data_hoje - timedelta(days=dias_atras_historico) 
        
        alunos_para_commit = []

        for aluno in alunos:
            # --- SIMULAÇÃO DE HISTÓRICO (Geração de Registros ÚNICOS) ---
            
            # Define o número de treinos em dois períodos: Histórico (longo) e Recente (últimos 30 dias)
            num_treinos_historico = random.randint(20, 40) # Treinos passados (3 a 6 meses)
            num_treinos_recentes = random.randint(1, 10)   # Treinos do mês atual (últimos 30 dias)

            # --- GERAÇÃO DE REGISTROS DE FREQUÊNCIA ---
            registros_frequencia = []
            
            # --- Período Histórico: entre data_inicio_historico e 30 dias atrás ---
            data_limite_historico = data_hoje - timedelta(days=30)
            dias_no_periodo_historico = (data_limite_historico - data_inicio_historico).days
            
            # Garante dias únicos para o histórico dentro do período
            dias_unicos_historico = set(random.sample(
                range(dias_no_periodo_historico), min(num_treinos_historico, dias_no_periodo_historico)
            ))

            for dia in dias_unicos_historico:
                data_base = data_inicio_historico + timedelta(days=dia)
                
                # ADICIONA HORA ALEATÓRIA: Garante unicidade de data_hora_registro
                hora_aleatoria = random.randint(6, 22) # Entre 6h e 22h
                minuto_aleatorio = random.randint(0, 59)
                segundo_aleatorio = random.randint(0, 59)
                data_registro = data_base.replace(hour=hora_aleatoria, minute=minuto_aleatorio, second=segundo_aleatorio)
                
                registros_frequencia.append(Frequencia(id_aluno=aluno.id_aluno, data_hora_registro=data_registro))

            # --- Período Recente (Mês Atual): últimos 30 dias ---
            dias_no_periodo_recente = 30
            
            # Garante dias únicos para o mês atual
            dias_unicos_recentes = set(random.sample(
                range(dias_no_periodo_recente), min(num_treinos_recentes, dias_no_periodo_recente)
            ))
            
            for dia in dias_unicos_recentes:
                data_base = data_hoje - timedelta(days=dia)
                
                # ADICIONA HORA ALEATÓRIA: Garante unicidade de data_hora_registro
                hora_aleatoria = random.randint(6, 22) 
                minuto_aleatorio = random.randint(0, 59)
                segundo_aleatorio = random.randint(0, 59)
                data_registro = data_base.replace(hour=hora_aleatoria, minute=minuto_aleatorio, second=segundo_aleatorio)
                
                registros_frequencia.append(Frequencia(id_aluno=aluno.id_aluno, data_hora_registro=data_registro))

            # Ordena a lista de registros antes de inserir e adiciona à sessão do BD
            registros_frequencia.sort(key=lambda x: x.data_hora_registro)
            db.session.add_all(registros_frequencia)

            # --- ATUALIZAÇÃO DA MENSALIDADE (UPDATE) ---
            nova_mensalidade = 200.00
            
            aluno.mensalidade = nova_mensalidade
            alunos_para_commit.append(aluno)
            
        # OPERAÇÃO BD: COMMIT (INSERT e UPDATE em lote)
        db.session.add_all(alunos_para_commit)
        db.session.commit()
        
        print(f"\nSucesso: Histórico simulado e corrigido para {len(alunos)} alunos.")
        print("Sucesso: Mensalidades e Histórico de Frequência atualizados.")
        print("NOTA: Duplicidade de data/hora corrigida e treinos do mês atual adicionados.")

if __name__ == "__main__":
    simular_historico_e_atualizar_mensalidades()