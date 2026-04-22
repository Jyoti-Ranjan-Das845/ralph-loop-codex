import argparse
import json
import sys
from dataclasses import replace

from .paths import normalize_workspace_root
from .promises import message_satisfies_promise
from .state import delete_state_file, load_state_or_cleanup, save_state_file
from .transcripts import TranscriptError, extract_last_assistant_message


class MalformedHookInputError(ValueError):
    pass


def handle_stop_hook(workspace_root, payload):
    workspace_root = normalize_workspace_root(workspace_root)
    state, had_corruption = load_state_or_cleanup(workspace_root)
    already_continued = isinstance(payload, dict) and bool(payload.get("stop_hook_active"))

    if had_corruption:
        return None
    if state is None:
        return None
    if not state.active:
        delete_state_file(workspace_root)
        return None
    if state.max_iterations > 0 and state.iteration >= state.max_iterations:
        delete_state_file(workspace_root)
        return None

    try:
        if already_continued and not _payload_has_any_message(payload):
            delete_state_file(workspace_root)
            return None
        assistant_message = _assistant_message_from_payload(payload)
    except (MalformedHookInputError, TranscriptError, json.JSONDecodeError):
        delete_state_file(workspace_root)
        return None

    if message_satisfies_promise(assistant_message, state.completion_promise):
        delete_state_file(workspace_root)
        return None

    next_state = replace(state, iteration=state.iteration + 1)
    save_state_file(next_state)
    return block_response(next_state.prompt, next_state.iteration, next_state.completion_promise)


def block_response(prompt, iteration, promise):
    if promise:
        system_message = (
            f"Ralph iteration {iteration} | "
            f"To stop: output <promise>{promise}</promise> only when it is true."
        )
    else:
        system_message = (
            f"Ralph iteration {iteration} | "
            "No completion promise set; the loop stops only at max iterations or cancel."
        )

    return {
        "decision": "block",
        "reason": prompt,
        "systemMessage": system_message,
    }


def _payload_has_any_message(payload):
    if not isinstance(payload, dict):
        return False
    last_message = payload.get("last_assistant_message")
    transcript_path = payload.get("transcript_path")
    return bool(isinstance(last_message, str) and last_message.strip()) or bool(
        isinstance(transcript_path, str) and transcript_path.strip()
    )


def _assistant_message_from_payload(payload):
    if not isinstance(payload, dict):
        raise MalformedHookInputError("hook payload must be an object")

    last_assistant_message = payload.get("last_assistant_message")
    if last_assistant_message is not None:
        if not isinstance(last_assistant_message, str):
            raise MalformedHookInputError("last_assistant_message must be a string")
        if last_assistant_message.strip():
            return last_assistant_message

    transcript_path = payload.get("transcript_path")
    if isinstance(transcript_path, str) and transcript_path.strip():
        return extract_last_assistant_message(transcript_path)

    raise MalformedHookInputError("payload does not contain a usable assistant message")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ralph-stop-hook")
    parser.add_argument(
        "--workspace-root",
        default=".",
        help="Workspace root that contains .codex/ralph-loop",
    )
    args = parser.parse_args(argv)

    raw_payload = sys.stdin.read()
    if raw_payload.strip():
        try:
            payload = json.loads(raw_payload)
        except json.JSONDecodeError:
            payload = None
    else:
        payload = {}

    response = handle_stop_hook(args.workspace_root, payload)
    if response is not None:
        print(json.dumps(response))
    return 0
