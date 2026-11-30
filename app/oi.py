@app.post("/api/eventos/{evento_id}/cancelamentos")
def cancelar_ingressos(evento_id: int, pedido: PedidoIngressos):
    try:
        resultado = repositorio.cancelar_ingressos(evento_id, pedido.quantidade)
        
        # Se retornar None, o evento não existe (404)
        if resultado is None:
            raise HTTPException(status_code=404, detail="Evento não encontrado")
            
        return resultado
        
    except repositorio.SaldoInsuficienteError:
        # Se lançar a exceção, não há saldo suficiente (409)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível cancelar mais ingressos do que os vendidos."
        )