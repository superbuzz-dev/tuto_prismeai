"""M2 — Enchaîner 2 questions dans la même conversation.

    python M2/discuter.py

La 2e question ne se comprend qu'avec la 1re : on renvoie le contextId reçu
pour rester dans le même fil de conversation.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

agent = next(a for a in client.agents.list() if a["name"] == "M2_Assistant simple_code")

# 1re question : nouvelle conversation
reponse = client.agents.messages.send(
    agent["id"],
    message={"parts": [{"text": "Cite une ville du sud de la France."}]},
)
print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])

# 2e question : même conversation, grâce au contextId de la 1re réponse
context_id = reponse["task"]["contextId"]
reponse = client.agents.messages.send(
    agent["id"],
    message={"parts": [{"text": "Combien d'habitants compte-t-elle ?"}], "contextId": context_id},
)
print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
