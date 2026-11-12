import asyncio
import json
import websockets

# Guarda as salas ativas: { "nome_sala": [websocket_jogador1, websocket_jogador2] }
salas = {}

async def gerenciar_jogador(websocket):
    sala_atual = None
    try:
        async for mensagem in websocket:
            dados = json.loads(mensagem)
            sala = dados.get("sala")

            if dados.get("tipo") == "entrar":
                sala_atual = sala
                if sala not in salas:
                    salas[sala] = []
                
                if len(salas[sala]) >= 2:
                    await websocket.send(json.dumps({"tipo": "erro", "msg": "Sala cheia!"}))
                    continue

                salas[sala].append(websocket)
                # Avisa se é o Jogador 1 (criador) ou Jogador 2 (convidado)
                jogador_num = len(salas[sala])
                await websocket.send(json.dumps({"tipo": "papel", "jogador": jogador_num}))

                # Se os 2 jogadores entraram, avisa o Jogador 1 para iniciar o WebRTC
                if jogador_num == 2:
                    await salas[sala][0].send(json.dumps({"tipo": "pronto"}))

            # Repassa ofertas, respostas e candidatos ICE diretamente para o outro jogador
            elif sala in salas:
                for cliente in salas[sala]:
                    if cliente != websocket:
                        await cliente.send(mensagem)

    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        if sala_atual and sala_atual in salas and websocket in salas[sala_atual]:
            salas[sala_atual].remove(websocket)
            if not salas[sala_atual]:
                del salas[sala_atual]

async def main():
    print("Servidor de Sinalização WebRTC rodando na porta 8765...")
    async with websockets.serve(gerenciar_jogador, "0.0.0.0", 8765):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
