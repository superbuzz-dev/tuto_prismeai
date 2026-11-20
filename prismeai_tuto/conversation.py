"""Parler à un agent : envoi d'un message (réponse complète) et extraction du texte."""
from typing import Any

from prismeai import PrismeAI


def ask(client: PrismeAI, agent_id: str, text: str, context_id: str | None = None) -> dict[str, Any]:
    """Envoie un message. Sans context_id : nouvelle conversation ; avec : on reprend le fil."""
    message: dict[str, Any] = {"parts": [{"text": text}]}
    if context_id:
        message["contextId"] = context_id
    return client.agents.messages.send(agent_id, message=message)


def _parts_text(parts) -> str:
    return "".join(p.get("text", "") for p in parts or [] if isinstance(p, dict))


def output_text(response: dict[str, Any]) -> str:
    """Texte de la réponse de l'agent.

    Format actuel : {"task": {"output": {"messages": [{"role": "agent", "parts": [{"text": …}]}]}}}
    Formats plus anciens tolérés : {"output": "…"} ou {"output": {"parts": […]}}.
    """
    out = (response.get("task") or response).get("output", "")
    if isinstance(out, str):
        return out
    if isinstance(out, dict) and "messages" in out:
        return "\n".join(_parts_text(m.get("parts")) for m in out["messages"] if m.get("role") == "agent")
    if isinstance(out, dict):
        return _parts_text(out.get("parts", [out]))
    if isinstance(out, list):
        return _parts_text(out)
    return str(out)


def context_id(response: dict[str, Any]) -> str | None:
    """Identifiant de la conversation, à renvoyer pour continuer le fil."""
    return (response.get("task") or response).get("contextId")


# ---------- Approbation humaine (tool_permissions : always_ask) ----------

def en_attente(response: dict[str, Any]) -> dict[str, Any] | None:
    """Appel d'outil en attente d'approbation, sinon None.

    La tâche est alors à l'état « input-required » et porte pendingApproval :
    {"toolName", "toolCallId", "arguments" (JSON en texte), "policy"}.
    """
    task = response.get("task") or response
    if (task.get("status") or {}).get("state") != "input-required":
        return None
    return task.get("pendingApproval")


def repondre_approbation(client: PrismeAI, agent_id: str, response: dict[str, Any], approuve: bool) -> dict[str, Any]:
    """Approuve (ou refuse) l'appel en attente, comme le bouton du chat.

    On répond À LA TÂCHE en pause (taskId + contextId) par une partie de données
    {"approved": …, "toolCallId": …}. tasks.resolve est réservé aux approbateurs désignés (approvers).
    """
    task = response.get("task") or response
    attente = en_attente(response)
    if attente is None:
        raise ValueError("aucun appel d'outil en attente d'approbation")
    message = {"role": "user", "contextId": task["contextId"], "taskId": task["id"],
               "parts": [{"data": {"approved": approuve, "toolCallId": attente["toolCallId"]},
                          "mediaType": "application/json"}]}
    return client.agents.messages.send(agent_id, message=message)
