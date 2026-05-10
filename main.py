from flask import Flask, request, Response
from twilio.twiml.messaging_response import MessagingResponse
from moderacao import processar_moderacao
from assunto import MENU_PRINCIPAL, LICOES, QUIZ

app = Flask(__name__)
db_usuarios = {}  # Memória temporária para estado e infrações [cite: 49, 55]

@app.route("/bot", methods=['POST'])
def bot():
    msg_recebida = request.values.get('Body', '').strip().lower()
    whatsapp_id = request.values.get('From')
    
    # Inicializa o estado do aluno
    if whatsapp_id not in db_usuarios:
        db_usuarios[whatsapp_id] = {'estado': 'menu', 'infracoes': 0, 'bloqueado': False}
    
    user = db_usuarios[whatsapp_id]
    resp = MessagingResponse()

    # 1. Verifica se já está banido
    if user['bloqueado']:
        return str(resp)

    # 2. Executa Moderação Obrigatória 
    aviso, banir = processar_moderacao(user, msg_recebida)
    if aviso:
        resp.message(aviso)
        return str(resp)

    # 3. Lógica de Navegação (if/else) [cite: 34, 35]
    if msg_recebida == 'menu':
        user['estado'] = 'menu'
        resp.message(MENU_PRINCIPAL)
    
    elif user['estado'] == 'menu':
        if msg_recebida == '1':
            resp.message(LICOES['1'] + "\n\nDigite 'menu' para voltar.")
        elif msg_recebida == '2':
            resp.message(LICOES['2'] + "\n\nDigite 'menu' para voltar.")
        elif msg_recebida == '3':
            if user['estado'] == 'bloqueio_parcial':
                resp.message("Acesso negado ao Quiz devido ao seu comportamento anterior.") 
            else:
                resp.message(QUIZ['pergunta'])
                user['estado'] = 'respondendo_quiz'
        elif msg_recebida == '4':
            # Implementação do Status de Comportamento (Obrigatório)
            infracoes = user['infracoes']
            status = "Regular" if infracoes == 0 else "Alerta (Acesso Limitado)" if infracoes == 2 else "Aviso Prévio"
            
            mensagem_status = (
                f"*Seu Status Educacional*\n\n"
                f"Infrações registradas: {infracoes}\n"
                f"Situação atual: {status}\n\n"
                "Lembre-se: Na 3ª infração, o bloqueio é definitivo."
            )
            resp.message(mensagem_status)
        else:
            resp.message("Opção inválida. Escolha 1, 2 ou 3.")
    elif user['estado'] == 'respondendo_quiz':
        if msg_recebida == QUIZ['correta']:
            resp.message("Parabéns! Você acertou. Digite 'menu' para continuar.")
        else:
            resp.message("Resposta incorreta. Estude os exemplos (Opção 2) e tente novamente.")
        user['estado'] = 'menu'

    return Response(str(resp), mimetype='text/xml')
if __name__ == "__main__":
    app.run(port=5000)