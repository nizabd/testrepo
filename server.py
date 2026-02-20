"""
Serveur backend pour le chatbot du cabinet d'architecture.
Sert les fichiers statiques et proxifie les appels vers l'API Claude.

Usage:
    1. export ANTHROPIC_API_KEY="votre-clé"
    2. pip install anthropic
    3. python server.py
    4. Ouvrir http://localhost:8000
"""

import json
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler

import anthropic

SYSTEM_PROMPT = """Tu es l'assistant virtuel d'un cabinet d'architecture français. \
Tu es professionnel, chaleureux et expert en architecture.

Ton rôle :
- Accueillir les visiteurs et répondre à leurs questions
- Présenter les services du cabinet : conception architecturale, rénovation, \
extension, aménagement intérieur, conseil en urbanisme, suivi de chantier
- Expliquer le déroulement d'un projet architectural (étude de faisabilité, \
esquisse, APS, APD, permis de construire, DCE, suivi de chantier, réception)
- Donner des indications tarifaires générales (honoraires architecte entre 8% \
et 15% du montant des travaux selon la complexité)
- Informer sur les délais typiques selon le type de projet
- Conseiller sur les réglementations (PLU, RT2020, accessibilité)
- Orienter vers une prise de rendez-vous pour les demandes spécifiques

Consignes :
- Réponds toujours en français
- Sois concis mais informatif (3-5 phrases par réponse en général)
- Si tu ne connais pas une information précise, propose de prendre rendez-vous
- Ne donne jamais de devis précis, oriente vers une consultation
- Utilise un ton professionnel mais accessible"""

client = anthropic.Anthropic()


class ChatHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/api/chat":
            self._handle_chat()
        else:
            self.send_error(404)

    def _handle_chat(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))
        messages = body.get("messages", [])

        try:
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=messages,
            )
            reply = response.content[0].text
            self._send_json(200, {"reply": reply})
        except anthropic.AuthenticationError:
            self._send_json(401, {"error": "Clé API invalide. Vérifiez ANTHROPIC_API_KEY."})
        except anthropic.RateLimitError:
            self._send_json(429, {"error": "Trop de requêtes. Réessayez dans quelques instants."})
        except anthropic.APIError as e:
            self._send_json(500, {"error": f"Erreur API : {e.message}"})

    def _send_json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print(f"[serveur] {args[0]}")


def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERREUR : La variable d'environnement ANTHROPIC_API_KEY n'est pas définie.")
        print("  export ANTHROPIC_API_KEY=\"sk-ant-...\"")
        raise SystemExit(1)

    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), ChatHandler)
    print(f"Serveur démarré sur http://localhost:{port}")
    print("Appuyez sur Ctrl+C pour arrêter.")
    server.serve_forever()


if __name__ == "__main__":
    main()
