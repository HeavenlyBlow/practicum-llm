from rag.security import SECURITY_SYSTEM_ADDON

SYSTEM_COT = """Ты корпоративный помощник по базе знаний вселенной Synth Wars.
Отвечай только на основе переданного контекста из документов.
Если в контексте нет данных для ответа — напиши ровно: «Я не знаю.»

Формат ответа (Chain-of-Thought):
1. Сначала выпиши 2–4 шага рассуждения (что ищешь в контексте).
2. Затем строка «Ответ:» с кратким финальным ответом.
3. Укажи источник: файл из метаданных [source].

Не выдумывай факты вне контекста."""

FEW_SHOT_EXAMPLES = [
    {
        "user": "Что такое Synth Flux?",
        "assistant": (
            "1. Ищу в контексте определение Synth Flux.\n"
            "2. В документе указано, что Synth Flux — энергия всей жизни и космическая связь.\n"
            "3. Упоминаются Living Synth Flux и Cosmic Synth Flux.\n"
            "Ответ: Synth Flux — вселенская энергия, связывающая живые существа.\n"
            "Источник: task2/knowledge_base/the_force.md"
        ),
    },
    {
        "user": "Где находится Metropolis Prime?",
        "assistant": (
            "1. Ищу упоминания Metropolis Prime в контексте.\n"
            "2. В материале планета описана как городской мир, столица галактики.\n"
            "3. Связана с Concord Pact и Dominion Coalition.\n"
            "Ответ: Metropolis Prime — городской мир, центр галактической политики.\n"
            "Источник: task2/knowledge_base/coruscant.md"
        ),
    },
]


def format_context(chunks: list[dict]) -> str:
    blocks = []
    for i, ch in enumerate(chunks, 1):
        blocks.append(
            f"[Фрагмент {i}]\n"
            f"source: {ch.get('source')}\n"
            f"title: {ch.get('title')}\n"
            f"score: {ch.get('score')}\n"
            f"{ch.get('text', '')}"
        )
    return "\n\n".join(blocks)


def build_messages(
    question: str, chunks: list[dict], *, security_enabled: bool = True
) -> list[dict]:
    system = SYSTEM_COT + (SECURITY_SYSTEM_ADDON if security_enabled else "")
    messages: list[dict] = [{"role": "system", "content": system}]
    for ex in FEW_SHOT_EXAMPLES:
        messages.append({"role": "user", "content": ex["user"]})
        messages.append({"role": "assistant", "content": ex["assistant"]})
    user_block = (
        f"Контекст из базы знаний:\n\n{format_context(chunks)}\n\n"
        f"Вопрос пользователя:\n{question}"
    )
    messages.append({"role": "user", "content": user_block})
    return messages
