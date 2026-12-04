# Relatório técnico de manutenção

**Estudante:**  
**Data:** 27/11/2026

## Estado inicial e diagnóstico
1- Ao executar a rota "GET /api/eventos", o resultado fornecido não foi o esperado, a mensagem que apareceu foi "Internal Server Error".

2- Ao executar a rota "GET /api/eventos", foi notada a falta de um evento já cadastrado.

3- Na rota "POST /api/eventos", ao cadastrar dados válidos de um evento, foi notado que, em vez de aparecer o código HTTP 201 Created, estava aparecendo o código 200 OK.

4- Ao executar a rota GET /api/eventos/{evento_id}/disponibilidade, foi notado um erro, pois, ao comprar os ingressos, em vez de a API fazer a subtração de ingressos comprados menos a quantidade de ingressos disponíveis, ela estava fazendo o oposto e somando as duas.

5- Na tentativa de executar os testes do endpoint POST /api/eventos/{evento_id}/ingressos, foram identificados dois erros. O primeiro é de capacidade na compra de ingressos: quando se tenta comprar mais ingressos do que a quantidade disponível, a API não barra a requisição, fazendo com que a consulta da capacidade do evento mostre um número de ingressos vendidos maior que a capacidade máxima. Já o segundo erro ocorre na mesma rota POST /api/eventos/{evento_id}/ingressos, que retorna erro interno do servidor (500) em vez do retorno esperado de evento não encontrado (404).

6- Ao executar a rota GET /api/relatorios/mais-vendidos, foi notado que o ranking não estava na ordem correta.

7- Ao tentar executar os testes, alguns processos não estavam funcionando. Por exemplo, ao tentar excluir uma quantidade de ingressos maior do que a quantidade de ingressos vendidos, o programa retorna um erro "500" inesperado, quando deveria retornar o erro "409".

9- notace que que ao execultar "GET/api/eventos" o evento de id 6 está com mais ingressos vendidos doque capacidade permitida.

## Intervenções
1- Analisando essa mensagem, foi notado que, no código do "repositorio.py", o banco que estava sendo referenciado para fazer as consultas era um banco vazio, então fizemos a mudança para um banco com valores existentes.

2- Abrimos o arquivo do banco de dados para realmente saber qual evento estava de fora da lista apresentada pela rota "GET /api/eventos". Ao comprovar que realmente havia um evento sendo ocultado, procuramos a raiz do porquê isso estava acontecendo e achamos o erro no código do arquivo "repositorio.py". O problema estava em uma regra de negócio inventada, que não existe em nenhum requisito, e isso faz com que haja um filtro e não mostre todos os eventos existentes naquele banco de dados. Para resolver esse problema de maneira simples, eu apenas removi e isolei essa regra de negócio do restante do código.

3- Ao analisar o código do arquivo "main.py", foi notado que o status "HTTP_200_OK" foi adicionado de maneira incorreta no código/decorador da rota. Após localizar o problema, foi feita a substituição para o devido código HTTP correspondente, "HTTP_201_CREATED".

4- Ao analisar o código do arquivo "repositorio.py", foi diagnosticado que o motivo de os valores estarem se somando ao usar a rota "GET /api/eventos/{evento_id}/disponibilidade" se dá por um erro de sintaxe atribuído ao código: em vez de usar o operador "-", foi usado o operador "+". Após isso, a correção foi feita e o resultado obtido foi o esperado.

5- Para fazer a correção de Rota (404): Adicionada a chamada repositorio.buscar_evento(evento_id) antes do bloco de compra. Se o evento não existir, a API agora retorna HTTP 404 imediatamente, em vez de disparar o erro de capacidade esgotada (409) ou erro interno (500). Ja a correção de Overbooking (409): A query de UPDATE no banco de dados foi alterada para validar se a nova compra ultrapassa a capacidade (WHERE (ingressos_vendidos + ?) <= capacidade). Caso ultrapasse, o repositório lança uma exceção que é capturada pela rota, retornando HTTP 409 (Conflict) em vez de erro 500. O banco permanece íntegro.

6- Inspecionando mais de perto o código, notou-se que havia um erro de sintaxe nos arquivos "repositorio.py". Então, foi adicionada uma cláusula "ORDER BY" para ordenar os eventos pelo número de ingressos vendidos, em ordem decrescente, e, em caso de empate, pelo ID do evento, em ordem crescente.

7- Correção de Cancelamento (409): Adicionada a condição AND ingressos_vendidos >= ? na query de UPDATE para impedir saldo negativo. O repositório lança SaldoInsuficienteError se a operação for recusada, e a rota captura esse erro, retornando HTTP 409 (Conflict). O evento inexistente retorna 404 e a quantidade inválida é barrada pelo schema (422). O banco é preservado via rollback.

8- PUT (/api/eventos/{id}): Criado schema com campos opcionais (422 automático para valores inválidos). O repositório valida se a nova capacidade não é menor que os ingressos vendidos (dispara 409). Sucesso retorna 200, evento inexistente retorna 404.

GET (/api/relatorios/ocupacao): Query SQL única com COUNT e SUM para calcular os totais. Uso de COALESCE para evitar retornos nulos. Retorna 200.

DELETE (/api/eventos/{id}): O repositório impede a exclusão se houver ingressos vendidos (dispara 409) e retorna None se o ID não existir (404). Sucesso retorna 204 No Content.

9- para solucionar esse problema é bem simples basta vc  execulta "POST/api/eventos/{evento_id}/cancelamentos" selecionr o id do evento e quantidade de ingressos que deseja caancelar. Nesse caso eu apenas cancelei a quantidade de ingressos que estava assima do limite, pois essa compra dessses ingressos foi feita antes da função que n permite exeder o limite de ingressos ser criada.

10- foi feita uma alteração no codigo do arqquivo "repositorio.py, main.py" pois ali avia uma falha que permitia a API aceita vendas acima do limite de ingressos que poderia ser vendido.

11- preenchimento do arquivo "README.md" e tambem foi implementado a declaraação como foi solicitado via email. 

## Validação
0- ![alt text](get-saude.png)

1- ![alt text](<get-eventos erro.png>)
1- ![alt text](<get-eventos correto.png>)

2- ![alt text](evidencia-banco-dados.png)
2- ![alt text](<get-eventos listagem completa.png>)

3- ![alt text](<cadastro de um novo evento.png>)
3- ![alt text](<cadastro novo evento com o código HTTP correto.png>)
3- ![alt text](<cadastro invalido com o codigo HTTP 422.png>)

4- ![alt text](<compra dos ingressos.png>)
4- ![alt text](<comprovante da compra dos ingressos.png>)
4- ![alt text](<comprovante da compra dos ingressos corrigido.png>)

5- ![alt text](<POST-venda válida 201.png>)
5- ![alt text](<POST-vagas insuficientes 409.png>)
5- ![alt text](<POST-para evento ausente 404.png>)
5- ![alt text](<cadastro invalido com o codigo HTTP 422-1.png>)

6- ![alt text](<ORDER BY-incorreto.png>)
6- ![alt text](<ORDER BY-correto.png>)

7- ![alt text](<409 e preservar os dados.png>)
7- ![alt text](<ID ausente 404.png>)
7- ![alt text](<quantidade não positiva 422.png>)

8- ![alt text](<GRT teste (api-relatorios-ocupacao.png>)
8- ![alt text](<DELETE Eventos sem vendas 204-1.png>)
8- ![alt text](<DELETE ID inexistente 404.png>)
8- ![alt text](<DELETE Eventos sem vendas 204.png>)
8- ![alt text](<PUT modificar nome 200.png>)
8- ![alt text](<PUT  ID inexistente 404.png>)
8- ![alt text](<PUT capacidade abaixo do total de ingressos vendidos 409.png>)
8- ![alt text](<PUT quantidade não positiva 422.png>)

9- ![alt text](<atualização dos ingressos id 6.png>)
9- ![alt text](<verificação da compra dos ingressos acima do limite.png>)

## Entrega e versionamento
1- commit 5bcd7892aab46ae84b1e37bd2fb83fd7df1514a9

2- commit 10fd1861cfde846493ecd8e0d1b76718c6ea65ba

3- commit 9296cd7b3161ed856fe07e71f6775783dd0daccb

4- commit 6805fd16acd883008cd3e834423e581afb387ad8

5- commit 49abe23e670890621acb5efa86bf48762ca124d4
 
6- commit f5c7aac9ef7394f90d89c19bba1d28a886f3812d

7- commit 617516a7262c7e039c119d2be96d694659649c23

8- commit 0ff6a97b835c4b5503b84fdeb5065939265c83f7

9- commit 54cdffcde2fee95a909adb5f2dea6b568b9f306d

10- commit 5bca2fb74b964c57b551dc870776b498c6ada0ff