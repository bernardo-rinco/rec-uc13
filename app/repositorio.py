"""Operações da API sobre o arquivo SQLite do projeto."""
import os
import sqlite3
from pathlib import Path
class CapacidadeEsgotadaError(Exception): # essa classe de exceção personalizada foi criada para indicar que a capacidade máxima de ingressos para um evento foi atingida.
    pass
class SaldoInsuficienteError(Exception): # essa classe de exceção personalizada foi criada para indicar que a quantidade de ingressos a ser cancelada é maior do que a quantidade de ingressos vendidos para um evento.
    pass
class CapacidadeInvalidaError(Exception): # essa classe de exceção personalizada foi criada para indicar que a capacidade de um evento não pode ser menor do que a quantidade de ingressos já vendidos.
    pass

RAIZ = Path(__file__).resolve().parents[1]
CAMINHO_BANCO = Path(os.environ.get(
    "UC13_DB_PATH", str(RAIZ / "dados" / "eventos.db")# nessa linha foi feita a troca do caminho do banco de dados para o caminho correto do arquivo eventos.db
))

def conectar():
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao

def listar_eventos():
    conexao = conectar()
    try:
        linhas = conexao.execute(
            """SELECT id, nome, capacidade, ingressos_vendidos
               FROM eventos
               ORDER BY id"""
        ).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conexao.close()
#    "WHERE capacidade >= 50" regra de negócio para filtrar eventos com capacidade maior ou igual a 50, mas foi removida para listar todos os eventos.
def buscar_evento(evento_id: int):
    conexao = conectar()
    try:
        linha = conexao.execute(
            "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
            (evento_id,),
        ).fetchone()
        return dict(linha) if linha is not None else None
    finally:
        conexao.close()

def criar_evento(nome: str, capacidade: int):
    conexao = conectar()
    try:
        cursor = conexao.execute(
            "INSERT INTO eventos (nome, capacidade, ingressos_vendidos) VALUES (?, ?, 0)",
            (nome, capacidade),
        )
        conexao.commit()
        return cursor.lastrowid
    finally:
        conexao.close()

def registrar_ingressos(evento_id: int, quantidade: int):
    conexao = conectar()
    try:
        cursor = conexao.execute(
            "UPDATE eventos SET ingressos_vendidos = ingressos_vendidos + ? WHERE id = ? AND (ingressos_vendidos + ?) <= capacidade",
            (quantidade, evento_id, quantidade),
        )# foi feita a adição de uma cláusula WHERE para garantir que a atualização só ocorra se a quantidade de ingressos vendidos mais a quantidade solicitada não exceder a capacidade do evento.

        if cursor.rowcount == 0: # foi feita a adição de uma verificação para garantir que a atualização ocorreu, caso contrário, lança uma exceção personalizada CapacidadeEsgotadaError.
            conexao.rollback()
            raise CapacidadeEsgotadaError("Capacidade do evento excedida ou evento não encontrado.")
        
        conexao.commit()
        linha = conexao.execute(
            "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
            (evento_id,),
        ).fetchone()
        return dict(linha) if linha is not None else None
    except Exception as e:
        conexao.rollback()
        raise e # foi feita a adição de um bloco try-except para capturar qualquer exceção que ocorra durante a execução da função e garantir que a transação seja revertida em caso de erro.
    finally:
        conexao.close()

def consultar_disponibilidade(evento_id: int):
    evento = buscar_evento(evento_id)
    if evento is None:
        return None
    return {
        "evento_id": evento["id"],
        "nome": evento["nome"],
        "capacidade": evento["capacidade"],
        "ingressos_vendidos": evento["ingressos_vendidos"],
        "vagas_disponiveis": evento["capacidade"] - evento["ingressos_vendidos"],# foi feito a substitição do operado "+" pelo "-" para receber o resultado esperado 
    }

def listar_mais_vendidos(limite: int = 3):
    conexao = conectar()
    try:
        linhas = conexao.execute(
            """SELECT id, nome, capacidade, ingressos_vendidos
            FROM eventos
            ORDER BY ingressos_vendidos DESC, id ASC
            LIMIT ?""", # foi feita a adição de uma cláusula ORDER BY para ordenar os eventos pelo número de ingressos vendidos em ordem decrescente e, em caso de empate, pelo ID do evento em ordem crescente.
            (limite,),
        ).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conexao.close()

def cancelar_ingressos(evento_id: int, quantidade: int):
    conexao = conectar()
    try:
        # A cláusula WHERE garante que só cancela se houver saldo suficiente
        cursor = conexao.execute(
            """UPDATE eventos
               SET ingressos_vendidos = ingressos_vendidos - ?
               WHERE id = ? AND ingressos_vendidos >= ?""",
            (quantidade, evento_id, quantidade),
        )
        
        # Se nenhuma linha foi afetada, ou o evento não existe ou não há saldo
        if cursor.rowcount == 0:
            conexao.rollback()
            
            # Verifica se o evento existe para diferenciar 404 de 409
            evento = buscar_evento(evento_id)
            if evento is None:
                return None  # Sinaliza 404 para a rota
            
            # Se o evento existe, o erro é falta de saldo
            raise SaldoInsuficienteError("Não há ingressos vendidos suficientes para cancelar.")
            
        conexao.commit()
        linha = conexao.execute(
            """SELECT id, nome, capacidade, ingressos_vendidos
               FROM eventos WHERE id = ?""",
            (evento_id,),
        ).fetchone()
        return dict(linha)
        
    except SaldoInsuficienteError:
        conexao.rollback()
        raise
    except Exception as e:
        conexao.rollback()
        raise e
    finally:
        conexao.close() # foi feita a adição de um bloco try-except para capturar qualquer exceção que ocorra durante a execução da função e garantir que a transação seja revertida em caso de erro.

def atualizar_evento(evento_id: int, nome: str | None, capacidade: int | None):
    conexao = conectar()
    try:
        evento = buscar_evento(evento_id)
        if evento is None:
            return None # Sinaliza 404

        novo_nome = nome if nome is not None else evento["nome"]
        nova_capacidade = capacidade if capacidade is not None else evento["capacidade"]

        # Regra de negócio: capacidade não pode ser menor que os ingressos já vendidos
        if nova_capacidade < evento["ingressos_vendidos"]:
            raise CapacidadeInvalidaError("Capacidade não pode ser menor que os ingressos vendidos.")

        cursor = conexao.execute(
            "UPDATE eventos SET nome = ?, capacidade = ? WHERE id = ?",
            (novo_nome, nova_capacidade, evento_id),
        )
        conexao.commit()
        
        linha = conexao.execute(
            "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
            (evento_id,),
        ).fetchone()
        return dict(linha)
    except Exception as e:
        conexao.rollback()
        raise e
    finally:
        conexao.close()

def obter_ocupacao():
    conexao = conectar()
    try:
        linha = conexao.execute(
            """SELECT 
                 COUNT(id) as total_eventos,
                 COALESCE(SUM(capacidade), 0) as capacidade_total,
                 COALESCE(SUM(ingressos_vendidos), 0) as ingressos_vendidos,
                 COALESCE(SUM(capacidade - ingressos_vendidos), 0) as vagas_disponiveis
               FROM eventos"""
        ).fetchone()
        return dict(linha)
    finally:
        conexao.close()

def deletar_evento(evento_id: int):
    conexao = conectar()
    try:
        evento = buscar_evento(evento_id)
        if evento is None:
            return None # Sinaliza 404

        # Regra de negócio: não pode deletar se houver vendas
        if evento["ingressos_vendidos"] > 0:
            raise SaldoInsuficienteError("Não é possível excluir um evento com ingressos vendidos.")

        conexao.execute("DELETE FROM eventos WHERE id = ?", (evento_id,))
        conexao.commit()
        return True # Sinaliza 204 (sucesso)
    except Exception as e:
        conexao.rollback()
        raise e
    finally:
        conexao.close() # foi feita a adição de um bloco try-except para capturar qualquer exceção que ocorra durante a execução da função e garantir que a transação seja revertida em caso de erro.