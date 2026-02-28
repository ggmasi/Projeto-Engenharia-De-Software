from app import app
from database import db
from sqlalchemy import text

def ver_banco():
    with app.app_context():
        # Pega o objeto de conexão direto com o banco
        connection = db.engine.connect()
        
        # Recupera os nomes de todas as tabelas mapeadas
        # (Se a tabela não aparecer, use inspector, mas metadata costuma bastar se os models foram importados)
        tabelas = db.metadata.tables.keys()
        
        print("="*40)
        print(f"BANCO DE DADOS: {db.engine.url.database}")
        print("="*40)

        if not tabelas:
            print("Nenhuma tabela encontrada no metadata.")
            print("Certifique-se de que 'from models import ...' está sendo executado no app.")
            return

        for tabela in tabelas:
            print(f"\n>>> TABELA: {tabela.upper()}")
            print("-" * 40)
            
            try:
                # Executa SQL puro para pegar tudo da tabela
                result = connection.execute(text(f"SELECT * FROM {tabela}"))
                rows = result.fetchall()
                keys = result.keys() # Nome das colunas

                if not rows:
                    print("  (Tabela Vazia)")
                else:
                    # Imprime cabeçalho das colunas
                    print(f"  | {' | '.join(keys)} |")
                    print("  " + "-" * (len(str(keys)) + 10))
                    
                    # Imprime cada linha
                    for row in rows:
                        # Converte os dados da linha para string para facilitar leitura
                        row_data = [str(item) for item in row]
                        print(f"  | {' | '.join(row_data)} |")
                        
            except Exception as e:
                print(f"  Erro ao ler tabela {tabela}: {e}")
            
            print("-" * 40)

        connection.close()

if __name__ == "__main__":
    ver_banco()