import re


PROMISE_PATTERN = re.compile(r"<promise>(.*?)</promise>", re.DOTALL)


def extract_completion_promise(text):
    if not isinstance(text, str):
        return None

    match = PROMISE_PATTERN.search(text)
    if match is None:
        return None

    promise = match.group(1).strip()
    return promise or None


def message_satisfies_promise(text, promise):
    if not promise or not isinstance(text, str):
        return False

    extracted = extract_completion_promise(text)
    return extracted == promise
