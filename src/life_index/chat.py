from typing import Protocol

import ollama


class ChatModel(Protocol):
    def chat(self, system: str, prompt: str) -> str:
        """Return the model's reply as text"""
        ...


class OllamaChat:
    """A chat model running in Ollama on this computer."""
    def __init__(self, model_name: str):
        self.model_name = model_name

    def chat(self, system: str, prompt: str) -> str:
        response = ollama.chat(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": system,
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            options={"temperature":0}
        )
        return response.message.content