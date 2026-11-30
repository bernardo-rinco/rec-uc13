"""API de eventos — projeto recebido para manutenção."""
from fastapi import FastAPI, HTTPException, status
from . import repositorio
from .schemas import EventoEntrada, PedidoIngressos
from .repositorio import registrar_ingressos, CapacidadeEsgotadaError # essa importação foi adicionada para permitir o uso da exceção personalizada CapacidadeEsgotadaError no código da API.
from .schemas import EventoEntrada, PedidoIngressos, EventoAtualizacao # essa importação foi adicionada para permitir o uso da classe EventoAtualizacao no código da API.

app = FastAPI(title="API de Eventos — UC-13", version="0.2")

@app.get("/api/saude")
def saude():
    return {"status": "ok", "servico": "eventos"}

@app.get("/api/eventos")
def listar():
    return repositorio.listar_eventos()

@app.get("/api/eventos/{evento_id}")
def consultar(evento_id: int):
    evento = repositorio.buscar_evento(evento_id)
    if evento is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return evento

@app.post("/api/eventos", status_code=status.HTTP_201_CREATED)#codigo HTTP_200_OK foi adicionado incorretamente para indicar que a criação do evento foi bem-sucedida
def cadastrar(dados: EventoEntrada):
    evento_id = repositorio.criar_evento(dados.nome, dados.capacidade)
    return {"id": evento_id, "nome": dados.nome, "capacidade": dados.capacidade,
            "ingressos_vendidos": 0}

@app.post("/api/eventos/{evento_id}/ingressos", status_code=status.HTTP_201_CREATED)
def comprar_ingressos(evento_id: int, pedido: PedidoIngressos):
    evento = repositorio.buscar_evento(evento_id)
    if evento is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    try: # foi atribuido uma estrtura de tratamentos de erros para capturar a exceção CapacidadeEsgotadaError e retornar um HTTP 409 Conflict com uma mensagem de erro apropriada.
        atualizado = repositorio.registrar_ingressos(evento_id, pedido.quantidade)
        return atualizado
    except repositorio.CapacidadeEsgotadaError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Não há ingressos suficientes disponíveis para este evento.") # foi feita duas alterações, a primeira foi a troca do tipo de exceção para Exception e a segunda foi a adição de uma mensagem de erro mais detalhada.

@app.get("/api/eventos/{evento_id}/disponibilidade")
def disponibilidade(evento_id: int):
    resultado = repositorio.consultar_disponibilidade(evento_id)
    if resultado is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return resultado

@app.get("/api/relatorios/mais-vendidos")
def relatorio_mais_vendidos():
    return repositorio.listar_mais_vendidos()

@app.post("/api/eventos/{evento_id}/cancelamentos")
def cancelar_ingressos(evento_id: int, pedido: PedidoIngressos):
    try:
        resultado = repositorio.cancelar_ingressos(evento_id, pedido.quantidade)

        if resultado is None:
            raise HTTPException(status_code=404, detail="Evento não encontrado")

        return resultado
    except repositorio.SaldoInsuficienteError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível cancelar mais ingressos do que os vendidos."
        )# foi feita a adição de um bloco try-except para capturar a exceção SaldoInsuficienteError e retornar um HTTP 409 Conflict com uma mensagem de erro apropriada.

@app.put("/api/eventos/{evento_id}", status_code=status.HTTP_200_OK)
def atualizar(evento_id: int, dados: EventoAtualizacao):
    try:
        resultado = repositorio.atualizar_evento(evento_id, dados.nome, dados.capacidade)
        if resultado is None:
            raise HTTPException(status_code=404, detail="Evento não encontrado")
        return resultado
    except repositorio.CapacidadeInvalidaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A capacidade não pode ser menor que o total de ingressos vendidos."
        )

@app.get("/api/relatorios/ocupacao", status_code=status.HTTP_200_OK)
def relatorio_ocupacao():
    return repositorio.obter_ocupacao()

@app.delete("/api/eventos/{evento_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(evento_id: int):
    try:
        resultado = repositorio.deletar_evento(evento_id)
        if resultado is None:
            raise HTTPException(status_code=404, detail="Evento não encontrado")
        # No FastAPI, retornar None com status 204 significa "No Content" (sucesso sem corpo)
    except repositorio.SaldoInsuficienteError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível excluir um evento que já possui vendas." # foi feita a adição de um bloco try-except para capturar a exceção SaldoInsuficienteError e retornar um HTTP 409 Conflict com uma mensagem de erro apropriada.
        )