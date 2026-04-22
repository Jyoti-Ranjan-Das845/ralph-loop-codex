import json
from pathlib import Path


class TranscriptError(ValueError):
    pass


def extract_last_assistant_message(transcript_path):
    path = Path(transcript_path)
    if not path.exists():
        raise TranscriptError("transcript file does not exist")

    raw_text = path.read_text(encoding="utf-8")
    if not raw_text.strip():
        raise TranscriptError("transcript file is empty")

    records = _load_records(raw_text)
    assistant_messages = []
    for record in records:
        text = _assistant_text(record)
        if text:
            assistant_messages.append(text)

    if not assistant_messages:
        raise TranscriptError("no assistant messages found")

    return assistant_messages[-1]


def _load_records(raw_text):
    stripped = raw_text.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        payload = json.loads(stripped)
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("messages", "transcript", "events"):
                value = payload.get(key)
                if isinstance(value, list):
                    return value
            return [payload]
        raise TranscriptError("unsupported JSON transcript shape")

    records = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise TranscriptError("invalid JSONL transcript") from exc

    if not records:
        raise TranscriptError("transcript file is empty")

    return records


def _assistant_text(record):
    if not isinstance(record, dict):
        return None

    candidates = [
        record,
        record.get("payload"),
        record.get("message"),
        record.get("payload", {}).get("message") if isinstance(record.get("payload"), dict) else None,
    ]

    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue

        is_assistant = candidate.get("role") == "assistant"
        if not is_assistant and candidate.get("type") == "agent_message":
            is_assistant = True

        if not is_assistant:
            continue

        text = _extract_text(candidate)
        if text:
            return text

    return None


def _extract_text(node):
    if isinstance(node, str):
        stripped = node.strip()
        return stripped or None

    if isinstance(node, list):
        parts = []
        for item in node:
            text = _extract_text(item)
            if text:
                parts.append(text)
        return "\n".join(parts) if parts else None

    if not isinstance(node, dict):
        return None

    if isinstance(node.get("text"), str):
        node_type = node.get("type")
        if node_type in {None, "text", "output_text", "input_text", "agent_message"}:
            stripped = node["text"].strip()
            if stripped:
                return stripped

    for key in ("content", "message", "payload"):
        if key in node:
            text = _extract_text(node[key])
            if text:
                return text

    return None
